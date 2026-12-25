"""Verify proposed audio dependencies in memory only, against a trusted lab root."""
import copy,json,subprocess
from pathlib import Path
from unittest.mock import patch

def exercise(pre,root,directory,model,reference,report):
    gate=root/pre.RECEIPT
    original=gate.read_bytes()
    candidate=json.loads(original)
    if candidate['features']!=['gpu'] or candidate['profile']!=model:
        raise ValueError('expected GPU-only shared profile')
    if report['model']!=model or report['active_features']!=['gpu']:
        raise ValueError('wrong model report')
    candidate['features']+=['pas','audio']
    for name,digest in report['modules'].items():
        if candidate['module_files'].setdefault(name,digest)!=digest:
            raise ValueError('conflicting module hash')
    for name,digest in report['firmware'].items():
        if reference['views'][model]['files'][name]['sha256']!=digest:
            raise ValueError('private input differs: '+name)
        candidate['firmware'][name]=dict(sha256=digest,source='https://fixture.invalid/offline',
            authorization_ref='Simulation only. No activation or distribution authorization.',
            license_notice='Private identity comparison only. No redistribution.')
    read=Path.read_bytes
    def invoke(cmd,capture):
        if not capture or cmd[:-1]!=['/sbin/modprobe','-i','-C','/dev/null','-d',str(root),'-S','7.2.6','--show-depends']:
            raise ValueError('only offline dependency lookup allowed')
        return subprocess.check_output(cmd,text=True)
    def run(data):
        with patch.object(Path,'read_bytes',lambda path:json.dumps(data).encode() if path==gate else read(path)):
            return pre.preflight(root,directory,'7.2.6',invoke,True)
    profile,_,names=run(candidate)
    pas=names.index('qcom_q6v5_pas')
    if profile!=model or not all(names.index(x)<pas for x in ('snd-soc-aw88166','snd-soc-es8326')) or names.index('snd-soc-sc8280xp')<=pas:
        raise ValueError('unexpected producer ordering')
    for case,why in [('pas','prerequisite mismatch'),('firmware','firmware hash mismatch'),('module','closure receipt mismatch')]:
        bad=copy.deepcopy(candidate)
        if case=='pas':bad['features'].remove('pas')
        elif case=='firmware':
            amp=next(k for k in report['firmware'] if k.endswith('/aw883xx_acf.bin'))
            bad['firmware'][amp]['sha256']='0'*64
        else:bad['module_files'].pop(next(k for k in report['modules'] if k.endswith('/snd-soc-aw88166.ko')))
        try:run(bad)
        except ValueError as error:
            if why not in str(error):raise
        else:raise ValueError('accepted '+case)
    if gate.read_bytes()!=original:raise ValueError('receipt changed')
    print('PASS simulated audio plan',model,len(names),'leaves, three invalid plans rejected')

def main(root,dtb,dtc,reference,report):
    import importlib.util,re
    from audit import topology
    root=Path(root).resolve(strict=True)
    if root==Path('/'):raise ValueError('isolated lab root required')
    directory=root/'usr/libexec/banana/sm7750'
    spec=importlib.util.spec_from_file_location('pre',directory/'beta3-owner-preload.py')
    pre=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pre)
    text=subprocess.check_output([dtc,'-q','-I','dtb','-O','dts',dtb],text=True)
    model=topology(text)
    shared=root/'usr/share/banana/sm7750/shared-profiles'/model
    if (root/pre.RECEIPT).read_bytes()!=(shared/'preload.json').read_bytes():
        raise ValueError('bind the matching lab profile before running')
    dt=root/pre.MODEL
    synthetic={root/'sys/module/firmware_class/parameters/path':b'\n'}
    for key in ['model','compatible']:
        prop,=re.findall(r'^\t'+key+r' = (.+);$',text,re.M)
        strings=re.findall(r'"([^"]+)"',prop)
        synthetic[dt/key]=b''.join(s.encode()+b'\0' for s in strings)
    records=json.loads(Path(report).read_bytes())
    row,=[x for x in records if x['model']==model]
    identity=json.loads(Path(reference).read_bytes())
    read=Path.read_bytes
    with patch.object(Path,'read_bytes',lambda path:synthetic[path] if path in synthetic else read(path)):
        exercise(pre,root,directory,model,identity,row)

if __name__=='__main__':
    import sys
    main(*sys.argv[1:])

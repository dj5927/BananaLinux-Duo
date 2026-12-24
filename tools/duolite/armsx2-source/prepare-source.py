#!/usr/bin/env python3
"""Fetch exactly reviewed source-text Git blobs, never the complete ARMSX2 archive."""
import argparse,hashlib,io,json,os,pathlib,subprocess,tarfile,tempfile
HERE=pathlib.Path(__file__).resolve().parent
COMMIT='28dba6071d25398032d830eda9ce3f675ac0e645'
TREE='2672bce11ec0cd4e8c601c64848c3d04883b43d6'
PLAN='d95d9db6015ab2d4d14b9953ed8ef69efcca65bd83ba7e3128ec0e0d8f2b10cd'
ARCHIVE='armsx2-'+COMMIT+'-selected-source.tar'
ARCHIVE_SHA='7be22824119ebe7509bb3ccbc6bb0545e7b10fba7d192331f488d8d71a195fd3'
ARCHIVE_SIZE=70041600
ORIGIN='https://github.com/ARMSX2/ARMSX2.git'
def need(ok,message):
    if not ok:raise ValueError(message)
def sha(data):return hashlib.sha256(data).hexdigest()
def git(repo,*args,input=None):
    env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,GIT_TERMINAL_PROMPT='0',
               GIT_NO_LAZY_FETCH='1',GIT_ALLOW_PROTOCOL='https')
    return subprocess.check_output(['git','-C',str(repo),'-c','credential.helper=','-c','protocol.file.allow=never',*args],
                                   input=input,env=env)
def objects(repo):
    out=git(repo,'cat-file','--batch-all-objects','--batch-check=%(objectname) %(objecttype)')
    return {x.split()[0] for x in out.decode().splitlines() if x.split()[1]=='blob'}
def verify_tree(repo,plan):
    need(git(repo,'rev-parse',COMMIT+'^{tree}').decode().strip()==TREE,'wrong upstream tree')
    rows={}
    for row in git(repo,'ls-tree','-rz',COMMIT).split(b'\0'):
        if not row:continue
        h,n=row.split(b'\t',1);mode,typ,oid=h.decode().split();rows[n.decode()]=(mode,typ,oid)
    for name,mode,oid in plan['selected']:
        p=pathlib.PurePosixPath(name)
        need(not p.is_absolute() and '..' not in p.parts and rows.get(name)==(mode,'blob',oid),
             'unexpected selected source path '+name)
    for name,mode,oid in plan['excluded_nontext']:
        need(rows.get(name)==(mode,'blob',oid),'unexpected excluded path '+name)
def verify_blob(d,oid):
    need(hashlib.sha1(b'blob '+str(len(d)).encode()+b'\0'+d).hexdigest()==oid,'unexpected Git blob bytes')
    need(not d.startswith((b'RIFF',b'OggS',b'ID3',b'fLaC',b'\x89PNG',b'\xff\xd8\xff',b'MZ',b'\x7fELF',
                           b'PK\x03\x04',b'\x1f\x8b',b'\xfd7zXZ',b'\x28\xb5\x2f\xfd')),'binary/media payload')
    try:text=d.decode('utf-16' if d.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig')
    except UnicodeDecodeError:text=d.decode('cp1252')
    need('\x00' not in text and all(ord(c)>=32 or c in '\r\n\t\f' for c in text),'nontext source bytes')
def archive(repo,plan,output):
    verify_tree(repo,plan)
    expected={r[2] for r in plan['selected']};need(objects(repo)==expected,'unexpected/missing object blobs')
    mt=int(git(repo,'show','-s','--format=%ct',COMMIT))
    need(mt==1798036769,'unexpected upstream commit time')
    tmp=output.with_name(output.name+'.partial')
    need(not output.exists() and not tmp.exists(),'refuse existing output')
    # No compression: reproducible across host zlib versions.
    try:
        with tarfile.open(tmp,'x',format=tarfile.USTAR_FORMAT) as tar:
            for name,mode,oid in plan['selected']:
                d=git(repo,'cat-file','blob',oid);verify_blob(d,oid)
                info=tarfile.TarInfo('armsx2-'+COMMIT+'/'+name)
                info.size=len(d);info.mode=int(mode,8)&0o777;info.mtime=mt;info.uid=info.gid=0;info.uname=info.gname=''
                tar.addfile(info,io.BytesIO(d))
        need(tmp.stat().st_size==ARCHIVE_SIZE and hashlib.file_digest(tmp.open('rb'),'sha256').hexdigest()==ARCHIVE_SHA,
             'filtered tar differs from reviewed bytes')
        os.link(tmp,output)
    finally:
        if tmp.exists():tmp.unlink()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('output_dir',type=pathlib.Path)
    ap.add_argument('--verified-local-object-repo',type=pathlib.Path,
                    help='Use independently fetched exact object set; no network and no full checkout allowed.')
    a=ap.parse_args();raw=(HERE/'source-plan.json').read_bytes();need(sha(raw)==PLAN,'unreviewed source plan')
    plan=json.loads(raw);need(plan['commit']==COMMIT and plan['tree']==TREE and len(plan['selected'])==2743 and
         len({r[2] for r in plan['selected']})==2738,'unexpected source plan shape')
    output=a.output_dir.resolve(strict=True)/ARCHIVE
    if a.verified_local_object_repo:archive(a.verified_local_object_repo.resolve(strict=True),plan,output)
    else:
        with tempfile.TemporaryDirectory(prefix='armsx2-exact-objects-') as d:
            repo=pathlib.Path(d);git(repo,'init','-q');git(repo,'remote','add','origin',ORIGIN)
            git(repo,'config','remote.origin.promisor','true');git(repo,'config','remote.origin.partialclonefilter','blob:none')
            git(repo,'-c','protocol.version=2','fetch','--depth=1','--no-tags','--filter=blob:none','origin',COMMIT)
            need(not objects(repo),'server did not honor blob:none metadata fetch')
            verify_tree(repo,plan)
            want=('\n'.join(sorted({r[2] for r in plan['selected']}))+'\n').encode()
            git(repo,'-c','protocol.version=2','fetch','--no-tags','--filter=blob:none','--no-write-fetch-head',
                '--no-recurse-submodules','origin','--stdin',input=want)
            archive(repo,plan,output)
    print('ARMSX2_FILTERED_SOURCE',ARCHIVE_SIZE,ARCHIVE_SHA,output)
if __name__=='__main__':main()

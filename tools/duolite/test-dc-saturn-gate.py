#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Synthetic gate denial tests; no actual ROM, build, license receipt or network."""
import contextlib,csv,hashlib,io,json,os,sys,tempfile,zipfile
from pathlib import Path
from importlib.machinery import SourceFileLoader
from unittest.mock import patch
w=SourceFileLoader('dc_saturn_witness',str(Path(__file__).with_name('dc-saturn-witness.py'))).load_module()
prior=SourceFileLoader('dc_saturn_prior',str(Path(__file__).with_name('dc-saturn-prior-legal.py'))).load_module()
SHA='c2c6476af0b87e8243358d1b7ed896515ef7ce56';TREE='a8aa23b0deac3a134384b92c4627156d54a89057'
def deny(fn,label):
    try:fn()
    except (AssertionError,ValueError,KeyError,zipfile.BadZipFile):print('PASS deny',label)
    else:raise AssertionError('accepted invalid '+label)
def legal_fixture(gate,base):
    headers=['PACKAGE','VERSION','LICENSE','LICENSE FILES','SOURCE ARCHIVE','SOURCE SITE','DEPENDENCIES WITH LICENSES']
    rows={'host':[headers.copy()],'target':[headers.copy()]};hashes={}
    for k,v in gate.graph.items():
        if not v['downloads']:continue
        n=k.removeprefix('host-');primary={gate.name:gate.name+'-'+gate.version+'.tar.gz','host-gettext-tiny':'gettext-tiny-0.3.2.tar.gz'}
        d=next(x for x in v['downloads'] if k not in primary or x['source']==primary[k])
        site=d['uris'][0].removeprefix('https+').removeprefix('http+')
        rows[v['type']].append([n,v['version'],v['licenses'].replace(' ,',','),' '.join(v['license_files'] or []),d['source'],site,gate.deps(k)])
        for notice,hs in gate.notice.get(k,{}).items():
            rel=f'{"host-" if v["type"]=="host" else ""}licenses/{n}-{v["version"]}/{notice}'
            hashes[rel]=dict(hs);hashes[rel].setdefault('sha256','1'*64)
    rows['host'].append(['buildroot','2026.02.3','GPL-2.0+','COPYING','not saved','not saved',''])
    hashes['host-licenses/buildroot/COPYING']={'sha256':w.BUILDROOT_COPYING}
    for k,name in [('host','host-manifest.csv'),('target','manifest.csv')]:
        with (base/name).open('w',newline='') as f:csv.writer(f).writerows(rows[k])
    for rel,hs in hashes.items():
        p=base/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'synthetic fixture only')
    (base/'.warnings').write_text('\n'.join(sorted(w.WARNINGS))+'\n')
    raw={k:{'downloads':v['downloads']} for k,v in gate.graph.items()}
    def fake_digest(path,alg='sha256'):return hashes[path.relative_to(base).as_posix()][alg]
    with patch.object(w,'digest',fake_digest):
        result=gate.legal(base,raw)
        p=base/'.warnings';old=p.read_text();p.write_text(old+'WARNING: new unknown\n')
        deny(lambda:gate.legal(base,raw),'unexpected warning');p.write_text(old)
        key=next(iter(hashes));alg=next(iter(hashes[key]));old=hashes[key][alg];hashes[key][alg]='0'*len(old)
        deny(lambda:gate.legal(base,raw),'altered notice hash');hashes[key][alg]=old
        p=base/'licenses/unexpected';p.write_bytes(b'not expected')
        deny(lambda:gate.legal(base,raw),'extra legal notice');p.unlink()
    return result
def prior_fixture(gate,legal,base):
    # Build a synthetic metadata-only legal receipt and ZIP.
    receipt={'schema':'banana-dc-saturn-legal-v1','engine':gate.engine,'commit':SHA,'tree':TREE,'locks':gate.lock_hash,'graph_packages':gate.pc,'archives':{str(i):{} for i in range(gate.sc+(gate.engine=='pirry-native'))},'source_selection_sha256':'1'*64,'legal':legal,'scope':'source/legal build-only, no redistribution clearance'}
    def zip_bytes(r):
        f=io.BytesIO()
        with zipfile.ZipFile(f,'w') as z:z.writestr('legal-receipt.json',w.canonical(r))
        return f.getvalue()
    raw=zip_bytes(receipt);repo=prior.REPO
    run={'id':123,'head_sha':SHA,'head_branch':'main','event':'workflow_dispatch','status':'completed','conclusion':'success','path':'.github/workflows/duolite-dc-saturn-legal.yml','repository':{'full_name':repo,'private':False},'head_repository':{'full_name':repo}}
    jobs={'total_count':1,'jobs':[{'name':'Exact legal witness ('+gate.engine+')','conclusion':'success','id':456}]}
    art={'total_count':1,'artifacts':[{'name':'dc-saturn-legal-'+gate.engine+'-'+SHA,'expired':False,'size_in_bytes':len(raw),'digest':'sha256:'+hashlib.sha256(raw).hexdigest(),'id':789,'workflow_run':{'id':123}}]}
    def execute(r=run,j=jobs,a=art,z=raw):
        with patch.object(prior,'request_json',side_effect=[r,j,a]),patch.object(prior,'download',return_value=z),patch.dict(os.environ,{'GITHUB_SHA':SHA,'BANANA_SOURCE_TREE':TREE,'GITHUB_REPOSITORY':repo,'LEGAL_RUN_ID':'123','GH_TOKEN':'synthetic-fixture'}),patch.object(sys,'argv',['fixture',gate.engine,str(base/'prior.json'),str(base/'binding.json')]):
            prior.main()
    execute()
    assert json.loads((base/'prior.json').read_text())==receipt
    deny(lambda:execute(r={**run,'head_sha':'a'*40}),'stale SHA')
    deny(lambda:execute(j={'total_count':1,'jobs':[{**jobs['jobs'][0],'name':'wrong engine'}]}),'wrong engine job')
    deny(lambda:execute(z=raw+b'tamper'),'tampered ZIP')
    other=zip_bytes({**receipt,'engine':'wrong engine'})
    changed={'total_count':1,'artifacts':[{**art['artifacts'][0],'digest':'sha256:'+hashlib.sha256(other).hexdigest(),'size_in_bytes':len(other)}]}
    deny(lambda:execute(a=changed,z=other),'wrong receipt engine')
for engine in w.ENGINES:
    with tempfile.TemporaryDirectory() as t:
        base=Path(t);gate=w.Gate(engine);l=legal_fixture(gate,base);prior_fixture(gate,l,base)
print('PASS synthetic independent legal and prior-artifact gates for both engines; no actual build')

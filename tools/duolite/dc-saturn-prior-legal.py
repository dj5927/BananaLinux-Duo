#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Verify a successful exact legal-only run and its small evidence-only ZIP."""
import hashlib,io,json,os,re,sys,urllib.error,urllib.parse,urllib.request,zipfile
from pathlib import Path
from importlib.machinery import SourceFileLoader
w=SourceFileLoader('dc_saturn_witness',str(Path(__file__).resolve().with_name('dc-saturn-witness.py'))).load_module()
REPO='dj5927/BananaLinux-Duo'
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def request_json(url,token):
    req=urllib.request.Request(url,headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'})
    with urllib.request.build_opener(NoRedirect).open(req,timeout=60) as r:return json.load(r)
def download(url,token):
    # Never carry the GitHub token to a signed artifact storage URL.
    req=urllib.request.Request(url,headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'})
    try:
        with urllib.request.build_opener(NoRedirect).open(req,timeout=60) as r:
            return r.read(2*1024*1024+1)
    except urllib.error.HTTPError as e:
        assert e.code in (301,302,303,307,308),e.code
        loc=e.headers['Location'];p=urllib.parse.urlparse(loc)
        assert p.scheme=='https' and not p.username and not p.password and p.hostname
        assert any(p.hostname==x or p.hostname.endswith('.'+x) for x in ('blob.core.windows.net','githubusercontent.com','actions.githubusercontent.com','github.com')),p.hostname
        with urllib.request.build_opener(w.SecureRedirect).open(urllib.request.Request(loc),timeout=60) as r:
            return r.read(2*1024*1024+1)
def main():
    engine=sys.argv[1];dest=Path(sys.argv[2]);bind=Path(sys.argv[3]);gate=w.Gate(engine)
    sha=os.environ['GITHUB_SHA'];tree=os.environ['BANANA_SOURCE_TREE'];rid=os.environ['LEGAL_RUN_ID'];token=os.environ['GH_TOKEN']
    assert os.environ['GITHUB_REPOSITORY']==REPO and re.fullmatch('[0-9]{1,20}',rid)
    assert re.fullmatch('[0-9a-f]{40}',sha) and re.fullmatch('[0-9a-f]{40}',tree)
    base=f'https://api.github.com/repos/{REPO}/actions/runs/{rid}'
    run=request_json(base,token)
    assert str(run['id'])==rid and run['head_sha']==sha and run['head_branch']=='main'
    assert run['event']=='workflow_dispatch' and run['status']=='completed' and run['conclusion']=='success'
    assert run['path']=='.github/workflows/duolite-dc-saturn-legal.yml'
    assert run['repository']['full_name']==REPO and not run['repository']['private']
    assert run['head_repository']['full_name']==REPO
    jobs=request_json(base+'/jobs?filter=latest',token)
    assert jobs['total_count']==1
    job=jobs['jobs'][0]
    assert job['name']=='Exact legal witness ('+engine+')' and job['conclusion']=='success'
    artifacts=request_json(base+'/artifacts',token);assert artifacts['total_count']==1
    art=artifacts['artifacts'][0];name='dc-saturn-legal-'+engine+'-'+sha
    assert art['name']==name and not art['expired'] and 0<art['size_in_bytes']<2*1024*1024
    assert re.fullmatch('sha256:[0-9a-f]{64}',art['digest'])
    if art.get('workflow_run'):assert art['workflow_run']['id']==int(rid)
    url=f'https://api.github.com/repos/{REPO}/actions/artifacts/{art["id"]}/zip'
    raw=download(url,token);assert len(raw)<=2*1024*1024 and hashlib.sha256(raw).hexdigest()==art['digest'].split(':')[1]
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.namelist()==['legal-receipt.json']
        info=z.getinfo('legal-receipt.json');assert 0<info.file_size<512*1024 and not info.is_dir()
        r=z.read(info)
    receipt=json.loads(r);assert r==w.canonical(receipt)
    assert receipt['schema']=='banana-dc-saturn-legal-v1' and receipt['engine']==engine and receipt['commit']==sha and receipt['tree']==tree
    assert receipt['locks']==gate.lock_hash and receipt['graph_packages']==gate.pc
    assert len(receipt['archives'])==gate.sc+(1 if engine=='pirry-native' else 0)
    assert len(receipt['legal']['copied_notice_sha256'])==gate.nc+1
    assert receipt['legal']['warnings']==sorted(w.WARNINGS)
    dest.write_bytes(r);bind.write_bytes(w.canonical({'legal_run_id':rid,'job_id':job['id'],'artifact_id':art['id'],'artifact_digest':art['digest'],'receipt_sha256':hashlib.sha256(r).hexdigest()}))
    print('PASS independent exact legal-only artifact',rid,job['id'],art['id'])
if __name__=='__main__':main()

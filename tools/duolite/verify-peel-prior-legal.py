#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Require an independent successful legal-only run on this exact public SHA."""
import json,os,re,sys,urllib.request
from pathlib import Path
repo='dj5927/BananaLinux-Duo'
sha=os.environ['GITHUB_SHA']
rid=os.environ['LEGAL_RUN_ID']
assert os.environ['GITHUB_REPOSITORY']==repo
assert re.fullmatch(r'[0-9]{1,20}',rid)
assert re.fullmatch(r'[0-9a-f]{40}',sha)
base='https://api.github.com/repos/'+repo+'/actions/runs/'+rid
def get(url):
    req=urllib.request.Request(url,headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],
      'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'})
    with urllib.request.urlopen(req,timeout=60) as response:return json.load(response)
run=get(base)
assert str(run['id'])==rid and run['head_sha']==sha and run['head_branch']=='main'
assert run['event']=='workflow_dispatch' and run['conclusion']=='success' and run['status']=='completed'
assert run['path']=='.github/workflows/duolite-public-peel-legal.yml'
assert run['repository']['full_name']==repo and not run['repository']['private']
assert run['head_repository']['full_name']==repo
jobs=get(base+'/jobs?filter=latest')
assert jobs['total_count']==1
job=jobs['jobs'][0]
assert job['name']=='Exact Peel source and legal notice witness' and job['conclusion']=='success'
p=Path(sys.argv[1]);p.parent.mkdir(parents=True,exist_ok=True)
p.write_text(json.dumps({'run_id':rid,'head_sha':sha,'job_id':job['id']})+'\n')
print('PASS independent exact legal-only run',rid,job['id'],sha)

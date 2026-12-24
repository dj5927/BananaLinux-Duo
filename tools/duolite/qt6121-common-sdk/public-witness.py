#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Observe exact public Qt package sources and notices. No compile/release permission."""
import csv
import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BASE = '679b9ead7620bbf193620d1ebf56f53c1764d37a'
QT_DIR = 'tools/duolite/qt6121-common-sdk'
WORKFLOW = '.github/workflows/duolite-public-qt.yml'
WORKFLOW_SHA = '53cc18429c059779c91040de4f3d8e7005290dcc72ba049cd6765bdddcaa4422'
LOCK = QT_DIR + '/public-graph-lock.json'
COMPILE_LOCK = QT_DIR + '/public-compile-lock.json'
COMPILE_SCOPE = 'isolated SDK compile/link only; no binary distribution, firmware or device activation'
ROOTS = ('qt6base','qt6multimedia','qt6shadertools','host-qt6tools','weston','xkeyboard-config')
g = runpy.run_path(str(HERE.parent/'public-build-gate.py'))
need,canon,digest,git = (g[x] for x in ('need','canon','digest','git'))

def receipt(work,name,obj):
    (work/'receipt'/name).write_bytes(canon(obj)+b'\n')

def identity(repo,commit):
    need(re.fullmatch('[0-9a-f]{40}',commit) and git(repo,'rev-parse','HEAD').decode().strip()==commit,'wrong public checkout identity')
    need(not git(repo,'status','--porcelain'),'dirty public checkout')
    cf=subprocess.run(['git','-C',str(repo),'config','--local','--name-only','--get-regexp',r'^(http\..*\.extraheader|credential\..*|url\..*\.insteadof)$'],capture_output=True)
    need(cf.returncode==1,'unsafe local credential config')
    rows=git(repo,'ls-tree','-rz','--full-tree',commit,'buildroot',QT_DIR,WORKFLOW,'tools/duolite/public-build-gate.py')
    inventory=[]
    for row in rows.split(b'\0'):
        if not row:continue
        mt,p=row.split(b'\t',1);mode,kind,oid=mt.decode().split();name=p.decode()
        need(g['path_ok'](name) and kind=='blob' and mode in ('100644','100755','120000'),'invalid recipe source entry')
        if name in (LOCK,COMPILE_LOCK):continue
        inventory.append([name,mode,oid])
    wf=g['safe_file'](repo,WORKFLOW)
    need(g['file_digest'](wf)==WORKFLOW_SHA,'unexpected Qt workflow bytes')
    need(inventory and g['safe_file'](repo,QT_DIR+'/prepare.py').is_file(),'empty Qt recipe inventory')
    return {'repository':'dj5927/BananaLinux-Duo','commit':commit,'tree':git(repo,'show','-s','--format=%T',commit).decode().strip(),
            'recipe_inventory_sha256':digest(canon(inventory)),'workflow_sha256':WORKFLOW_SHA,'buildroot_commit':BASE,
            'scope':'Qt source metadata and reviewed legal observation only'}

def metadata(repo,commit,work):
    ident=identity(repo,commit)
    br=(work/'qa/br').resolve(strict=True)
    need(git(br,'rev-parse','HEAD').decode().strip()==BASE,'wrong Buildroot base')
    observed=(work/'qa/DEPENDENCIES.txt').read_text().splitlines()
    names=sorted(set(observed)|set(ROOTS))
    need(observed==sorted(set(observed)) and 60<len(names)<180,'unexpected Qt package closure')
    allinfo=json.loads((work/'show-info.json').read_text())
    plan={};archives={};errors=[]
    for name in names:
        if name not in allinfo:
            errors.append({'package':name,'reason':'missing show-info entry'});continue
        try:
            v=allinfo[name]
            need(g['TOKEN'].fullmatch(name),'invalid package name')
            entries=[]
            for x in v.get('downloads',[]):
                archive=x['source'];uris=x['uris'];sub=v.get('dl_dir')
                need(isinstance(archive,str) and g['TOKEN'].fullmatch(archive) and archive not in ('.','..'),'bad archive key')
                need(isinstance(sub,str) and g['TOKEN'].fullmatch(sub) and sub not in ('.','..'),'bad archive directory')
                need(isinstance(uris,list) and uris,'missing download origins')
                # The Qt package-only closure requires public upstream source;
                # no repository asset, private/local URI, or binary donor.
                for u in uris:g['origin'](u)
                h=g['hash_declarations'](v,archive,br,repo)
                key=sub+'/'+archive
                need(key not in archives or archives[key]==h,'conflicting archive hash')
                archives[key]=h;entries.append({'source':archive,'uris':uris,'sha256':h})
            plan[name]={'version':v.get('version'),'licenses':v.get('licenses'),'license_files':v.get('license_files',[]),
                        'redistributable':v.get('redistributable'),'dl_dir':v.get('dl_dir'),'dependencies':sorted(v.get('dependencies',[])),'downloads':entries}
        except (OSError,KeyError,TypeError,ValueError) as e:
            # Do not publish a rejected URI or local filesystem path.
            msg=str(e)
            safe=msg if re.fullmatch(r'missing/conflicting SHA256 for [A-Za-z0-9._+~=-]+',msg) else 'invalid origin, hash declaration or package metadata'
            errors.append({'package':name,'reason':safe})
    need(not any((work/'dl').iterdir()),'metadata must precede any archive download')
    result={'identity':ident,'package_count':len(plan),'package_names':names,
            'graph_sha256':digest(canon(plan)),'archives':archives,'archive_count':len(archives),
            'errors':errors,'graph':plan,'compile_approved':False,'distribution_approved':False}
    receipt(work,'metadata.json',result)
    print('QT_PUBLIC_METADATA',len(plan),len(archives),result['graph_sha256'])
    for error in errors:print('QT_METADATA_ERROR',canon(error).decode())
    need(not errors and len(plan)==len(names) and archives,'Qt source graph incomplete; no source fetch')
    return result

def admitted(repo,commit,work):
    result=json.loads(g['safe_file'](work,'receipt/metadata.json').read_text())
    ident=identity(repo,commit)
    need(result['identity']==ident and not result['errors'] and result['graph_sha256']==digest(canon(result['graph'])),'metadata receipt identity mismatch')
    graph=result['graph'];archives={}
    for v in graph.values():
        for e in v['downloads']:
            key=v['dl_dir']+'/'+e['source'];h=e['sha256']
            need(key not in archives or archives[key]==h,'archive conflict')
            archives[key]=h
    need(archives==result['archives'] and len(graph)==result['package_count'],'metadata archive/graph mismatch')
    expected={'schema':1,'scope':'source and legal witness only; no compile or redistribution',
              'recipe_inventory_sha256':ident['recipe_inventory_sha256'],'workflow_sha256':ident['workflow_sha256'],
              'buildroot_commit':BASE,'graph_sha256':result['graph_sha256'],'package_count':len(graph),'archives':archives}
    # No default lock exists. A separately reviewed source-plan approval must
    # commit precisely this object; every host-dependent graph change fails.
    lock=json.loads(g['safe_file'](repo,LOCK).read_text())
    need(lock==expected,'missing or stale reviewed Qt source graph lock')
    return result

def admit(repo,commit,work):
    result=admitted(repo,commit,work)
    need(not any((work/'dl').iterdir()),'source witness requires cold directory')
    (work/'package-targets.txt').write_text('\n'.join(sorted(result['graph']))+'\n')
    print('QT_SOURCE_PLAN_ONLY',result['graph_sha256'])

def archives(repo,commit,work):
    result=admitted(repo,commit,work)
    hashes=[]
    for name,h in sorted(result['archives'].items()):
        p=g['safe_file'](work/'dl',name)
        need(g['file_digest'](p)==h,'wrong downloaded source SHA '+name)
        hashes.append({'key':name,'sha256':h,'bytes':p.stat().st_size})
    receipt(work,'archives.json',{'graph_sha256':result['graph_sha256'],'archives':hashes,'compile_approved':False})
    return result

def legal(repo,commit,work,rc):
    result=archives(repo,commit,work)
    out=work/'qa/out/legal-info';reports={};notices=[]
    log=g['safe_file'](work,'legal-info.log').read_text(errors='replace')
    # Named *-all-legal-info targets deliberately do not call the global
    # legal-info finalizer. Buildroot stores actual warnings in .warnings;
    # the global finalizer would copy its header and .warnings into README.
    # Read the genuine scoped warning file directly, never synthesize a README
    # or invoke a global target that could collect unrelated packages.
    need(not (out/'README').exists() and not (out/'README').is_symlink(),'unexpected global legal-info output')
    br=(work/'qa/br').resolve(strict=True)
    headers={}
    for name in ('README.header','README.warnings-header'):
        rel='support/legal-info/'+name
        raw=g['safe_file'](br,rel).read_bytes()
        need(raw and raw==git(br,'show',BASE+':'+rel),'Buildroot legal header mismatch')
        headers[name]=digest(raw)
    warning_path=g['safe_file'](out,'.warnings')
    warning_text=warning_path.read_text(errors='strict')
    need('WARNING: the Buildroot source code has not been saved' in warning_text.splitlines(),'missing mandatory Buildroot warning')
    need(all(x.startswith('WARNING:') for x in warning_text.splitlines() if x.strip()),'unrecognized Buildroot warning record')
    errors=[];warnings=[]
    for text in (log,warning_text):
        for line in text.splitlines():
            s=line.strip()
            if s.startswith(('ERROR:','WARNING:')):
                # Keep only public package/notice diagnostic text and remove private paths.
                s=s.replace(str(work),'<work>').replace(str(repo),'<source>')
                (errors if s.startswith('ERROR:') else warnings).append(s)
    for fname in ('manifest.csv','host-manifest.csv'):
        p=out/fname
        if not p.is_file() or p.is_symlink():continue
        rows=list(csv.reader(p.open(newline='',encoding='utf-8')))
        need(rows and rows[0][0].strip().upper()=='PACKAGE','invalid legal manifest')
        reports[fname]={'sha256':g['file_digest'](p),'rows':rows}
    for directory in ('licenses','host-licenses'):
        for p in sorted((out/directory).rglob('*')):
            need(not p.is_symlink(),'unsafe notice path')
            if p.is_file():
                name=p.relative_to(out).as_posix()
                notices.append({'path':name,'sha256':g['file_digest'](g['safe_file'](out,name)),'bytes':p.stat().st_size})
    graph=result['graph']
    expected_packages={k for k,v in graph.items() if v['downloads']}|{'host-buildroot'}
    actual_packages=[]
    for manifest,v in reports.items():
        for row in v['rows'][1:]:
            p=row[0]
            actual_packages.append(('host-' if manifest=='host-manifest.csv' and not p.startswith('host-') else '')+p)
    expected_notices={'host-licenses/buildroot/COPYING'}
    for name,v in graph.items():
        if not v['downloads']:continue
        host=name.startswith('host-')
        prefix=('host-licenses/' if host else 'licenses/')+(name[5:] if host else name)+'-'+v['version']+'/'
        for f in v['license_files']:expected_notices.add(prefix+f)
    actual_notices={x['path'] for x in notices}
    missing_packages=sorted(expected_packages-set(actual_packages))
    extra_packages=sorted(set(actual_packages)-expected_packages)
    missing_notices=sorted(expected_notices-actual_notices)
    extra_notices=sorted(actual_notices-expected_notices)
    duplicate_packages=len(actual_packages)!=len(set(actual_packages))
    receipt(work,'legal.json',{'scope':'named package legal-info, not global image finalization',
            'graph_sha256':result['graph_sha256'],'exit_code':rc,'errors':errors,'warnings':warnings,
            'warning_file_sha256':g['file_digest'](warning_path),'pinned_legal_headers_sha256':headers,
            'manifests':reports,'notices':notices,'notice_sha256':digest(canon(notices)),
            'expected_manifest_packages':len(expected_packages),'expected_notice_paths':len(expected_notices),
            'missing_packages':missing_packages,'extra_packages':extra_packages,'duplicate_packages':duplicate_packages,
            'missing_notices':missing_notices,'extra_notices':extra_notices,
            'compile_approved':False,'distribution_approved':False})
    print('QT_LEGAL_NOTICE_WITNESS',len(notices),rc)
    for warning in warnings:print('QT_LEGAL_WARNING',warning)
    need(any('TOOLCHAIN_EXTERNAL_BOOTLIN_LICENSE_FILES not defined' in x for x in warnings),
         'missing external Bootlin license-file warning')
    need(rc==0 and not errors and len(reports)==2 and notices and not duplicate_packages and
         not (missing_packages or extra_packages or missing_notices or extra_notices),
         'incomplete named legal witness; no approvals')


def compile_admit(repo,commit,work):
    result=admitted(repo,commit,work)
    ident=result['identity']
    legal=json.loads(g['safe_file'](work,'receipt/legal.json').read_text())
    source=json.loads(g['safe_file'](work,'receipt/qt-source-licenses.json').read_text())
    actual=json.loads(g['safe_file'](work,'receipt/archives.json').read_text())
    need(legal['graph_sha256']==result['graph_sha256']==actual['graph_sha256'] and legal['exit_code']==0 and not legal['errors'],'actual legal witness did not succeed')
    need(legal['compile_approved'] is False and legal['distribution_approved'] is False and source['distribution_qualified'] is False,'invalid witness scope')
    need(legal['notice_sha256']==digest(canon(legal['notices'])) and legal['notices'] and len(legal['manifests'])==2,'incomplete legal receipt')
    need(legal['scope']=='named package legal-info, not global image finalization' and
         legal['expected_manifest_packages']==sum(len(x['rows'])-1 for x in legal['manifests'].values()) and
         legal['expected_notice_paths']==len(legal['notices']) and not legal['duplicate_packages'] and
         not any(legal[k] for k in ('missing_packages','extra_packages','missing_notices','extra_notices')) and
         re.fullmatch('[0-9a-f]{64}',legal['warning_file_sha256']) and legal['pinned_legal_headers_sha256'],
         'actual named legal warning/coverage evidence incomplete')
    need({a['key']:a['sha256'] for a in actual['archives']}==result['archives'],'actual archive receipt changed')
    for a in actual['archives']:
        p=g['safe_file'](work/'dl',a['key'])
        need(p.stat().st_size==a['bytes'] and g['file_digest'](p)==a['sha256'],'actual archive changed before compile')
    # Complete actual witness including warnings, manifest rows and license notices.
    lock=json.loads(g['safe_file'](repo,COMPILE_LOCK).read_text())
    reviewed=lock.get('legal_witness',{})
    need(set(reviewed)=={'run_id','artifact_sha256'} and re.fullmatch('[0-9]+',reviewed['run_id']) and re.fullmatch('[0-9a-f]{64}',reviewed['artifact_sha256']),'missing reviewed legal witness identity')
    expected={'schema':1,'scope':COMPILE_SCOPE,'recipe_inventory_sha256':ident['recipe_inventory_sha256'],
        'workflow_sha256':ident['workflow_sha256'],'buildroot_commit':BASE,
        'graph_sha256':result['graph_sha256'],'package_count':result['package_count'],
        'archive_receipt_sha256':digest(canon(actual)),'legal_receipt_sha256':digest(canon(legal)),
        'qt_source_license_receipt_sha256':digest(canon(source)),'legal_witness':reviewed,
        'rights_review':'Open-source and host toolchain inputs for isolated compilation only; preserve license obligations; no source archives, binaries or firmware redistributed.'}
    need(lock==expected,'actual notices or reviewed compile-only rights lock mismatch')
    receipt(work,'compile-admission.json',{'scope':COMPILE_SCOPE,'commit':commit,'graph_sha256':result['graph_sha256'],
        'lock_sha256':digest(canon(lock)),'legal_witness':reviewed,'distribution_approved':False})
    print('QT_PUBLIC_COMPILE_LINK_ONLY_ADMITTED',result['graph_sha256'])

if __name__=='__main__':
    try:
        op,source,commit,work,*extra=sys.argv[1:]
        source=Path(source).resolve(strict=True);work=Path(work).resolve(strict=True)
        if op=='stage':receipt(work,'identity.json',identity(source,commit))
        elif op=='metadata':metadata(source,commit,work)
        elif op=='admit':admit(source,commit,work)
        elif op=='archives':archives(source,commit,work)
        elif op=='legal' and len(extra)==1:legal(source,commit,work,int(extra[0]))
        elif op=='compile-admit' and not extra:compile_admit(source,commit,work)
        else:raise ValueError('unknown witness command')
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as e:
        sys.exit('Qt witness blocked: '+str(e))

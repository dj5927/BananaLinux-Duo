#!/usr/bin/env python3
"""Exact public metadata and non-redistributed legal witness; no build/rights approval."""
import hashlib,json,os,runpy,stat,subprocess,sys
from pathlib import Path
g=runpy.run_path(str(Path(__file__).with_name('public-build-gate.py')))
need=g['need'];digest=g['digest'];canon=g['canon'];git=g['git']
ROOT_REPO='dj5927/BananaLinux-Duo'
def stage(repo,commit,repo_name,work):
    repo=Path(repo).resolve(strict=True);work=Path(work).resolve(strict=True)
    need(repo_name==ROOT_REPO and git(repo,'rev-parse','HEAD').decode().strip()==commit,'wrong exact public checkout')
    cf=subprocess.run(['git','-C',str(repo),'config','--local','--name-only','--get-regexp',r'^(http\..*\.extraheader|credential\..*|url\..*\.insteadof)$'],capture_output=True)
    need(cf.returncode==1,'unsafe local credential config')
    rows={}
    for row in git(repo,'ls-tree','-rz','--full-tree',commit).split(b'\0'):
        if not row:continue
        mt,p=row.split(b'\t',1);mode,kind,oid=mt.decode().split();name=p.decode()
        need(g['path_ok'](name) and name not in rows and kind=='blob' and mode in ('100644','100755','120000'),'unsafe metadata source path')
        need(not name.startswith('ota/') and name!='ota' and (not name.startswith('.github/workflows/') or name in g['WORKFLOW_PATHS']),'private feed or unexpected workflow')
        rows[name]=(mode,oid)
    need(g['WORKFLOW'] in rows and rows[g['WORKFLOW']][0]=='100644','missing metadata rootfs workflow')
    src=work/'source';src.mkdir(mode=0o700)
    inv=[];workflows={}
    proc=subprocess.Popen(['git','-C',str(repo),'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    try:
        for name,(mode,oid) in sorted(rows.items()):
            proc.stdin.write((oid+'\n').encode());proc.stdin.flush()
            got,kind,n=proc.stdout.readline().decode().split()
            need(got==oid and kind=='blob','wrong metadata blob identity')
            b=proc.stdout.read(int(n));need(proc.stdout.read(1)==b'\n','truncated metadata blob')
            need(hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==oid,'wrong metadata blob bytes')
            if name==g['LOCK']:continue
            if name in g['WORKFLOW_PATHS']:
                need(mode=='100644','wrong workflow mode')
                h=digest(b)
                need(name!=g['QT_WORKFLOW'] or h==g['QT_WORKFLOW_SHA'],'unreviewed Qt workflow hash')
                need(name!=g['SM_KERNEL_WORKFLOW'] or h==g['SM_KERNEL_WORKFLOW_SHA'],'unreviewed SM7750 kernel workflow hash')
                need(name!=g['SM_COMMON_WORKFLOW'] or h==g['SM_COMMON_WORKFLOW_SHA'],'unreviewed SM7750 common workflow hash')
                need(name!=g['SM_COMPILE_WORKFLOW'] or h==g['SM_COMPILE_WORKFLOW_SHA'],'unreviewed SM7750 compile workflow hash')
                workflows[name]=h;continue
            dest=src/name;dest.parent.mkdir(parents=True,exist_ok=True)
            need(not dest.exists() and not dest.is_symlink(),'duplicate metadata source')
            if mode=='120000':
                value=b.decode();need(g['link_ok'](name,value),'unsafe metadata source symlink')
                dest.symlink_to(value)
            else:
                with dest.open('xb') as f:f.write(b)
                dest.chmod(int(mode,8)&0o777)
            inv.append([name,mode,digest(b)])
    finally:
        proc.stdin.close();proc.stdout.close();need(proc.wait()==0,'metadata Git blob failure')
    info={'scope':'metadata-only, no build lock or approval','repository':repo_name,'commit':commit,'tree':git(repo,'show','-s','--format=%T',commit).decode().strip(),'source_inventory_sha256':digest(canon(inv)),'source_entry_count':len(inv),'workflow_sha256':workflows}
    (work/'witness-source-inventory.json').write_bytes(canon(inv))
    (work/'witness-source-identity.json').write_bytes(canon(info))
    print('WITNESS_SOURCE '+canon(info).decode())
def verify_source(work):
    info=json.loads((work/'witness-source-identity.json').read_text())
    inv=json.loads((work/'witness-source-inventory.json').read_text())
    need(info.get('scope')=='metadata-only, no build lock or approval' and info.get('repository')==ROOT_REPO and digest(canon(inv))==info.get('source_inventory_sha256') and len(inv)==info.get('source_entry_count'),'metadata receipt mismatch')
    src=work/'source';expected={p:(m,h) for p,m,h in inv};seen=set()
    for base,dirs,files in os.walk(src,followlinks=False):
        for name in dirs+files:
            p=Path(base)/name
            if p.is_dir() and not p.is_symlink():continue
            rel=p.relative_to(src).as_posix();need(rel in expected and rel not in seen,'unexpected metadata source')
            mode,h=expected[rel]
            if p.is_symlink():need(mode=='120000' and digest(os.readlink(p).encode())==h,'metadata symlink changed')
            else:need(p.is_file() and stat.S_IMODE(p.stat().st_mode)==int(mode,8)&0o777 and g['file_digest'](p)==h,'metadata source bytes/mode changed')
            seen.add(rel)
    need(seen==set(expected),'missing metadata source')
    need(not any((src/p).exists() for p in ('.git','.github/workflows','ota',g['LOCK'])),'unsafe metadata source')
    return info
def observe(work,combined=False):
    work=Path(work).resolve(strict=True)
    info=verify_source(work);src=work/'source';br=work/'buildroot'
    need(git(br,'rev-parse','HEAD').decode().strip()==g['BUILDROOT'],'wrong Buildroot commit')
    a=json.loads((work/'show-info.json').read_text());plan={};archives={}
    for k,v in sorted(a.items()):
        need(g['TOKEN'].fullmatch(k),'bad metadata package')
        dd=[]
        for x in v.get('downloads',[]):
            name=x['source'];urls=x['uris'];sub=v.get('dl_dir')
            need(g['TOKEN'].fullmatch(name) and name not in ('.','..') and isinstance(sub,str) and g['TOKEN'].fullmatch(sub) and sub not in ('.','..'),'bad metadata archive key')
            need(isinstance(urls,list) and urls,'missing metadata origin')
            if len(urls)==1 and urls[0].startswith('local+'):
                local={'banana-ui':'ui','bananad':'system/bananad'}.get(k)
                need(local is not None and Path(urls[0][6:]).resolve()==(src/local).resolve(),'unexpected metadata local source')
                dd.append({'source':name,'uris':['local:'+local],'sha256':None});continue
            if any(u.startswith(('file+','file://')) for u in urls):entry=g['repo_file_download'](k,name,sub,urls,v,br,src)
            else:
                for u in urls:
                    # This exact official BananaDS wget transport is already
                    # independently witnessed in the per-engine source lane.
                    if combined and k=='bananads' and name=='b735f96b3acf8bfaba12004c7a7d53a3e95d5355.tar.gz' and u=='wget+https://github.com/Bananalinux/SuperDrastic/archive':
                        g['origin'](u[5:])
                    else:g['origin'](u)
                entry={'source':name,'uris':urls,'sha256':g['hash_declarations'](v,name,br,src)}
            key=sub+'/'+name;h=entry['sha256']
            need(key not in archives or archives[key]==h,'conflicting metadata archive hash')
            archives[key]=h;dd.append(entry)
        plan[k]={'version':v.get('version'),'licenses':v.get('licenses'),'license_files':v.get('license_files',[]),'redistributable':v.get('redistributable'),'dl_dir':v.get('dl_dir'),'dependencies':sorted(v.get('dependencies',[])),'downloads':dd}
        print('WITNESS_PACKAGE '+canon({'package':k,'metadata':plan[k]}).decode())
    need(not any((work/'dl').iterdir()),'metadata witness must not fetch package sources')
    result={**info,'buildroot_commit':g['BUILDROOT'],'download_graph_sha256':digest(canon(plan)),'package_count':len(plan),'download_count':len(archives),'scope':'metadata-only, no rights/build lock'}
    (work/'witness-graph.json').write_bytes(canon(plan))
    print('WITNESS_GRAPH '+canon(result).decode())
# A separate legal-only graph, never a rootfs or package compile lock.
SA_COMBINED_GRAPH_SHA256='1cba9b0a8f9e556bde016fa4939871ca7d8813f443c9603de3a2fb1528835c71'
SA_COMBINED_FLAGS={
    'BR2_PACKAGE_BANANADS','BR2_BANANA_DUOLITE_BANANADS_NATIVE_PILOT',
    'BR2_BANANA_DUOLITE_BANANADS_PACKAGE_ONLY','BR2_PACKAGE_DUO_EASYRPG_PLAYER',
    'BR2_PACKAGE_BANANA_KYUHACHI','BR2_PACKAGE_BANANA_GBADS',
    'BR2_PACKAGE_BANANA_DUCKSTATION_LEGACY',
}
def combined_prepare(work):
    import re
    work=Path(work).resolve(strict=True);verify_source(work)
    config=g['safe_file'](work,'out/.config')
    text=config.read_text()
    need('BR2_BANANA_DUOLITE_OWNER_CLEAN_ROOT=y' in text.splitlines(),'wrong combined owner-clean base')
    for key in sorted(SA_COMBINED_FLAGS):
        text=re.sub(r'^(?:# )?'+key+r'(?:=.*| is not set)\n','',text,flags=re.M)+key+'=y\n'
    config.write_text(text)
def combined_config(work):
    work=Path(work).resolve(strict=True)
    lines=set(g['safe_file'](work,'out/.config').read_text().splitlines())
    need(all(key+'=y' in lines for key in SA_COMBINED_FLAGS),'combined SA package configuration missing')
    need('BR2_BANANA_DUOLITE_OWNER_CLEAN_ROOT=y' in lines and 'BR2_DOWNLOAD_FORCE_CHECK_HASHES=y' in lines,'combined owner-clean/hash controls missing')
    forbidden=('BR2_PACKAGE_LINUX_FIRMWARE','BR2_PACKAGE_QCOM_ADRENO_FIRMWARE',
               'BR2_PACKAGE_ROCKNIX_EXTRA_FIRMWARE','BR2_PACKAGE_DRASTIC','BR2_PACKAGE_SUPERDRASTIC',
               'BR2_PACKAGE_DUO_SUPERDRASTIC_WITNESS','BR2_PACKAGE_BANANA_ARMSX2',
               'BR2_PACKAGE_BANANA_PPSSPP_SA202','BR2_PACKAGE_HOST_GENIMAGE')
    need(not any(key+'=y' in lines for key in forbidden),'unrelated or donor package in combined graph')
SA_COMBINED_NEW_PACKAGES={
    'banana-duckstation-legacy','banana-gbads','banana-gbads-mgba','banana-kyuhachi',
    'bananads','duo-easyrpg-liblcf','duo-easyrpg-player','fluidsynth','fmt',
    'harfbuzz','host-icu','icu','inih','opus','pixman',
}
# Exact canonical GNU HTTPS, legal-only combined lane. The actual hosted
# autoconf mirror redirect failed TLS SAN verification. Six exact direct
# endpoints were independently witnessed in the SuperDraStic lane and
# the five additional combined graph endpoints independently fetched
# direct 200 with pinned SHA256 and byte size. No redirects or TLS bypass.
SA_COMBINED_GNU_HTTPS = {
    'autoconf-archive/autoconf-archive-2023.02.20.tar.xz':('https+https://ftpmirror.gnu.org/autoconf-archive', 'https://ftp.gnu.org/gnu/autoconf-archive/autoconf-archive-2023.02.20.tar.xz', 678184, '71d4048479ae28f1f5794619c3d72df9c01df49b1c628ef85fde37596dc31a33'),
    'autoconf/autoconf-2.72.tar.xz':('https+https://ftpmirror.gnu.org/autoconf', 'https://ftp.gnu.org/gnu/autoconf/autoconf-2.72.tar.xz', 1389680, 'ba885c1319578d6c94d46e9b0dceb4014caafe2490e437a0dbca3f270a223f5a'),
    'automake/automake-1.16.5.tar.xz':('https+https://ftpmirror.gnu.org/automake', 'https://ftp.gnu.org/gnu/automake/automake-1.16.5.tar.xz', 1601740, 'f01d58cd6d9d77fbdca9eb4bbd5ead1988228fdb73d6f7a201f5f8d6b118b469'),
    'bash/bash-5.2.37.tar.gz':('https+https://ftpmirror.gnu.org/bash', 'https://ftp.gnu.org/gnu/bash/bash-5.2.37.tar.gz', 11128314, '9599b22ecd1d5787ad7d3b7bf0c59f312b3396d1e281175dd1f8a4014da621ff'),
    'bison/bison-3.8.2.tar.xz':('https+https://ftpmirror.gnu.org/bison', 'https://ftp.gnu.org/gnu/bison/bison-3.8.2.tar.xz', 2817324, '9bba0214ccf7f1079c5d59210045227bcf619519840ebfa80cd3849cff5a5bf2'),
    'gawk/gawk-5.3.2.tar.xz':('https+https://ftpmirror.gnu.org/gawk', 'https://ftp.gnu.org/gnu/gawk/gawk-5.3.2.tar.xz', 3749260, 'f8c3486509de705192138b00ef2c00bbbdd0e84c30d5c07d23fc73a9dc4cc9cc'),
    'gettext-tiny/gettext-0.22.4.tar.xz':('https://ftpmirror.gnu.org/gettext', 'https://ftp.gnu.org/gnu/gettext/gettext-0.22.4.tar.xz', 10255384, '29217f1816ee2e777fa9a01f9956a14139c0c23cc1b20368f06b2888e8a34116'),
    'gperf/gperf-3.3.tar.gz':('https+https://ftpmirror.gnu.org/gperf', 'https://ftp.gnu.org/gnu/gperf/gperf-3.3.tar.gz', 1831294, 'fd87e0aba7e43ae054837afd6cd4db03a3f2693deb3619085e6ed9d8d9604ad8'),
    # Hosted canonical origin timed out mid-file. Linux Kernel Archives'
    # GNU mirror (https://mirrors.kernel.org/) served this exact archive
    # direct HTTPS 200, same size/hash. Use only these three verified late-stage mirror endpoints.
    'libtool/libtool-2.4.6.tar.xz':('https+https://ftpmirror.gnu.org/libtool', 'https://mirrors.kernel.org/gnu/libtool/libtool-2.4.6.tar.xz', 973080, '7c87a8c2c8c0fc9cd5019e402bed4292462d00a718a7cd5f11218153bf28b26f'),
    'm4/m4-1.4.21.tar.xz':('https+https://ftpmirror.gnu.org/m4', 'https://mirrors.kernel.org/gnu/m4/m4-1.4.21.tar.xz', 2080016, 'f25c6ab51548a73a75558742fb031e0625d6485fe5f9155949d6486a2408ab66'),
    'readline/readline-8.3.tar.gz':('https+https://ftpmirror.gnu.org/readline', 'https://mirrors.kernel.org/gnu/readline/readline-8.3.tar.gz', 3419642, 'fe5383204467828cd495ee8d1d3c037a7eba1389c22bc6a041f627976f9061cc'),
}
def combined_https_plan(work):
    info=verify_source(work);combined_config(work)
    p=json.loads(g['safe_file'](work,'witness-graph.json').read_text())
    receipt=json.loads(g['safe_file'](work,'legal-witness-plan.json').read_text())
    need(len(p)==201 and digest(canon(p))==SA_COMBINED_GRAPH_SHA256 and
         receipt.get('source')==info and receipt.get('graph_sha256')==SA_COMBINED_GRAPH_SHA256 and
         receipt.get('scope')=='source-only legal observation; no rights or build approval',
         'combined GNU transport is not exact reviewed legal graph')
    observed={};downloads={}
    for v in p.values():
        for x in v['downloads']:
            if x['sha256'] is None:continue
            key=v['dl_dir']+'/'+x['source']
            need(g['path_ok'](key) and key.count('/')==1,'unsafe combined archive path')
            need(downloads.get(key,x['sha256'])==x['sha256'],'conflicting combined archive')
            downloads[key]=x['sha256']
            if any(u.startswith(('https+https://ftpmirror.gnu.org/','https://ftpmirror.gnu.org/')) for u in x['uris']):
                need(len(x['uris'])==1 and key in SA_COMBINED_GNU_HTTPS,'unreviewed GNU mirror archive '+key)
                row=(x['uris'][0],x['sha256'])
                need(observed.get(key,row)==row,'conflicting GNU mirror source '+key)
                observed[key]=row
    need(len(downloads)==168 and receipt.get('archives')==downloads and
         observed=={k:(v[0],v[3]) for k,v in SA_COMBINED_GNU_HTTPS.items()},
         'combined canonical GNU transport source set differs')
    need(receipt.get('new_package_notices')==combined_notice_plan(work,p),'combined source notice plan changed')
    return SA_COMBINED_GNU_HTTPS
def combined_https_rows(expected):
    return [{'key':key,'declared_uri':declared,'https_url':url,'effective_url':url,
             'sha256':sha,'bytes':size,'http_status':200}
            for key,(declared,url,size,sha) in sorted(expected.items())]
def combined_https_seed(work):
    work=Path(work).resolve(strict=True)
    expected=combined_https_plan(work)
    dl=work/'dl';audit=work/'combined-gnu-https-transport.json'
    need(dl.is_dir() and dl.resolve(strict=True)==dl and not dl.is_symlink() and not any(dl.iterdir()) and
         not os.path.lexists(audit),'combined HTTPS seed requires cold download directory')
    for row in combined_https_rows(expected):
        key=row['key'];url=row['https_url'];size=row['bytes'];sha=row['sha256']
        target=dl/key;target.parent.mkdir(mode=0o700)
        part=target.parent/'.verified-https.part'
        need(not os.path.lexists(target) and not os.path.lexists(part),'unexpected combined GNU destination')
        # Direct 200 only: curl must not follow any redirect.
        raw=subprocess.run(['curl','--fail','--silent','--show-error','--proto','=https','--proto-redir','=https',
            '--connect-timeout','10','--max-time','120','--max-filesize',str(size),'--retry','2',
            '--output',str(part),'--write-out','%{http_code}\n%{url_effective}\n%{size_download}\n%{redirect_url}\n',url],
            check=True,text=True,stdout=subprocess.PIPE,timeout=380).stdout
        need(raw==f'200\n{url}\n{size}\n\n','combined GNU HTTPS endpoint/size changed '+key)
        f=g['safe_file'](target.parent,part.name)
        need(f.stat().st_size==size and g['file_digest'](f)==sha,'combined GNU HTTPS bytes changed '+key)
        os.link(f,target);f.unlink()
        print('SA_COMBINED_GNU_HTTPS '+canon(row).decode(),flush=True)
    with audit.open('xb') as f:f.write(canon({'scope':'combined legal-only official HTTPS transport',
        'graph_sha256':SA_COMBINED_GRAPH_SHA256,'transports':combined_https_rows(expected)}))
def combined_https_verify(work):
    expected=combined_https_plan(work)
    rows=combined_https_rows(expected)
    audit=json.loads(g['safe_file'](work,'combined-gnu-https-transport.json').read_text())
    need(audit=={'scope':'combined legal-only official HTTPS transport',
        'graph_sha256':SA_COMBINED_GRAPH_SHA256,'transports':rows},'combined GNU HTTPS receipt differs')
    for row in rows:
        f=g['safe_file'](work/'dl',row['key'])
        need(f.stat().st_size==row['bytes'] and g['file_digest'](f)==row['sha256'],'combined GNU seeded archive changed '+row['key'])
def combined_notice_plan(work,plan):
    # Prior per-engine exact source rights are reused only to compare pinned
    # archive/version/license and notice bytes, not to confer distribution.
    src=work/'source';br=work/'buildroot'
    raw=json.loads(g['safe_file'](work,'show-info.json').read_text())
    rights={n:json.loads(g['safe_file'](src,'docs/DUOLITE-PUBLIC-SA-RIGHTS/'+n+'.json').read_text())['packages']
        for n in ('bananads','gbads','kyuhachi','easyrpg','duckstation-legacy')}
    notices={}
    for name in sorted(SA_COMBINED_NEW_PACKAGES):
        v=plan[name]
        archives={d['source']:d['sha256'] for d in v['downloads']}
        old=[rows[name]['evidence'] for rows in rights.values() if name in rows and
             rows[name].get('status')=='reviewed' and
             rows[name].get('evidence',{}).get('declared_version')==v['version'] and
             rows[name].get('evidence',{}).get('declared_license')==v['licenses'] and
             rows[name].get('evidence',{}).get('archives')==archives]
        need(old,'combined package source rights evidence differs '+name)
        for notice in v['license_files']:
            h=g['hash_declarations'](raw[name],notice,br,src)
            need(any(m.get('notice_sha256',{}).get(notice)==h for m in old),'combined source notice differs '+name+' '+notice)
            # Buildroot pkg-generic.mk strips host- from RAWNAME/BASENAME_RAW;
            # host and target notice trees remain separate.
            host=name.startswith('host-');rawname=name[5:] if host else name
            rel=('host-licenses/' if host else 'licenses/')+rawname+'-'+v['version']+'/'+notice
            need(g['path_ok'](rel) and rel not in notices,'duplicate combined notice identity')
            notices[rel]=h
    need(len(notices)==61,'combined added package notice count differs')
    return notices
def combined_output_guard(work):
    for name in ('target','images','host','staging'):
        path=work/'out'/name
        need(not path.is_symlink() and (not path.exists() or not any(x.is_file() or x.is_symlink() for x in path.rglob('*'))),'combined legal witness produced install/build payload '+name)
    forbidden_stamps={'.stamp_built','.stamp_target_installed','.stamp_staging_installed','.stamp_host_installed','.stamp_images_installed'}
    build=work/'out/build'
    need(not any(f.name in forbidden_stamps for f in build.glob('*/*')),'combined legal witness unexpectedly compiled or installed a package')
def legal_scope(combined):
    return (SA_COMBINED_GRAPH_SHA256,201,168) if combined else (LEGAL_GRAPH_SHA256,186,153)
LEGAL_GRAPH_SHA256='1192a552483a60a50fad3648d35cc7d0c52bed9b61e871cb486141066e5e940b'
def legal_plan(work,commit,combined=False):
    work=Path(work).resolve(strict=True);info=verify_source(work)
    need(info['commit']==commit and len(commit)==40,'legal witness exact source head mismatch')
    plan=json.loads(g['safe_file'](work,'witness-graph.json').read_text())
    graph_sha,package_count,archive_count=legal_scope(combined)
    if combined:combined_config(work)
    need(digest(canon(plan))==graph_sha and len(plan)==package_count,'legal witness graph is not exactly reviewed')
    archives={}
    for k,v in plan.items():
        for entry in v['downloads']:
            h=entry['sha256']
            if h is None:
                need(k in ('banana-ui','bananad') and entry['uris']==['local:'+{'banana-ui':'ui','bananad':'system/bananad'}[k]],'unexpected local source')
                continue
            key=v['dl_dir']+'/'+entry['source']
            need(g['path_ok'](key) and g['DIGEST'].fullmatch(h) and (key not in archives or archives[key]==h),'invalid legal archive key/hash')
            archives[key]=h
    need(len(archives)==archive_count and not any((work/'dl').iterdir()),'legal witness must start from exact approved archives and empty download directory')
    receipt={'source':info,'graph_sha256':graph_sha,'archives':archives,'scope':'source-only legal observation; no rights or build approval'}
    if combined:
        notice_plan=combined_notice_plan(work,plan)
        receipt['new_package_notices']=notice_plan
        print('SA_COMBINED_PRIOR_NOTICES '+canon({'count':len(notice_plan),'sha256':digest(canon(notice_plan)),'scope':'source provenance only'}).decode())
    (work/'legal-witness-plan.json').write_bytes(canon(receipt))
    print('LEGAL_WITNESS_PLAN '+canon({'commit':commit,'tree':info['tree'],'source_inventory_sha256':info['source_inventory_sha256'],'graph_sha256':graph_sha,'archive_count':len(archives),'plan_sha256':digest(canon(receipt))}).decode())
def check_legal_downloads(work,combined=False):
    work=Path(work).resolve(strict=True);info=verify_source(work)
    receipt=json.loads(g['safe_file'](work,'legal-witness-plan.json').read_text())
    graph_sha,package_count,archive_count=legal_scope(combined)
    if combined:combined_config(work)
    need(receipt['source']==info and receipt['graph_sha256']==graph_sha and receipt['scope']=='source-only legal observation; no rights or build approval','legal witness receipt mismatch')
    plan=json.loads(g['safe_file'](work,'witness-graph.json').read_text())
    need(digest(canon(plan))==graph_sha and len(plan)==package_count,'legal witness graph changed')
    expected={v['dl_dir']+'/'+x['source']:x['sha256'] for v in plan.values() for x in v['downloads'] if x['sha256'] is not None}
    need(receipt['archives']==expected and len(expected)==archive_count,'legal witness archive map changed')
    if combined:
        need(receipt.get('new_package_notices')==combined_notice_plan(work,plan),'combined prior notice plan changed')
    for name,h in sorted(expected.items()):
        p=g['safe_file'](work/'dl',name);need(g['file_digest'](p)==h,'legal witness downloaded archive SHA mismatch '+name)
        print('LEGAL_WITNESS_ARCHIVE '+canon({'key':name,'sha256':h,'bytes':p.stat().st_size}).decode())
    if combined:combined_https_verify(work)
    print('LEGAL_WITNESS_DOWNLOADS '+canon({'count':len(expected),'sha256':digest(canon(expected))}).decode())
def legal_report(work,rc,combined=False):
    import csv
    work=Path(work).resolve(strict=True);check_legal_downloads(work,combined)
    log=g['safe_file'](work,'legal-info.log').read_text(errors='replace')
    out=work/'out/legal-info'
    readme=(out/'README').read_text(errors='replace') if (out/'README').is_file() and not (out/'README').is_symlink() else ''
    traces={'readme':readme,'log':log}
    errors={k:sorted(x.strip() for x in v.splitlines() if x.strip().startswith('ERROR:')) for k,v in traces.items()}
    warnings={k:sorted(x.strip() for x in v.splitlines() if x.strip().startswith('WARNING:')) for k,v in traces.items()}
    for k,items in errors.items():
        for x in items:print('LEGAL_WITNESS_ERROR '+canon({'where':k,'text':x}).decode())
    for k,items in warnings.items():
        for x in items:print('LEGAL_WITNESS_WARNING '+canon({'where':k,'text':x}).decode())
    manifests={};notices=[]
    for name in ('manifest.csv','host-manifest.csv'):
        p=out/name
        if p.is_file() and not p.is_symlink():
            rows=list(csv.reader(p.open(newline='',encoding='utf-8')))
            need(rows and rows[0][0].strip().upper()=='PACKAGE','missing legal-info header '+name)
            manifests[name]={'sha256':g['file_digest'](p),'rows':len(rows)-1}
            for row in rows[1:]:print('LEGAL_WITNESS_MANIFEST '+canon({'manifest':name,'row':row}).decode())
    for directory in ('licenses','host-licenses'):
        base=out/directory
        if base.is_dir() and not base.is_symlink():
            for p in sorted(base.rglob('*')):
                need(not p.is_symlink(),'unsafe generated notice symlink')
                if p.is_file():
                    row={'path':p.relative_to(out).as_posix(),'sha256':g['file_digest'](g['safe_file'](out,p.relative_to(out).as_posix())),'bytes':p.stat().st_size}
                    notices.append(row);print('LEGAL_WITNESS_NOTICE '+canon(row).decode())
    if combined:
        combined_output_guard(work)
        receipt=json.loads(g['safe_file'](work,'legal-witness-plan.json').read_text())
        actual={x['path']:x['sha256'] for x in notices}
        expected=receipt['new_package_notices']
        need(all(actual.get(path)==h for path,h in expected.items()),'combined actual new package notice bytes incomplete or changed')
        print('SA_COMBINED_ACTUAL_NOTICES '+canon({'count':len(expected),'sha256':digest(canon(expected)),'scope':'actual legal witness; no distribution approval'}).decode())
    report={'scope':'source-only legal observation; no rights or build approval','exit_code':int(rc),'log_sha256':g['file_digest'](work/'legal-info.log'),'readme_sha256':digest(readme.encode()),'warnings_sha256':digest(canon(warnings)),'errors':errors,'warnings':warnings,'manifests':manifests,'notices_count':len(notices),'notices_sha256':digest(canon(notices))}
    print('LEGAL_WITNESS_RESULT '+canon(report).decode())
    need(int(rc)==0 and readme and len(manifests)==2 and all(x['rows']>0 for x in manifests.values()) and notices and not any(errors.values()),'legal witness incomplete or unresolved ERROR; no approval')
if __name__=='__main__':
    try:
        if len(sys.argv)==6 and sys.argv[1]=='stage':stage(*sys.argv[2:])
        elif len(sys.argv)==3 and sys.argv[1]=='graph':observe(sys.argv[2])
        elif len(sys.argv)==4 and sys.argv[1]=='legal-plan':legal_plan(sys.argv[2],sys.argv[3])
        elif len(sys.argv)==3 and sys.argv[1]=='legal-downloads':check_legal_downloads(sys.argv[2])
        elif len(sys.argv)==4 and sys.argv[1]=='legal-report':legal_report(sys.argv[2],sys.argv[3])
        elif len(sys.argv)==3 and sys.argv[1]=='sa-combined-prepare':combined_prepare(sys.argv[2])
        elif len(sys.argv)==3 and sys.argv[1]=='sa-combined-graph':
            combined_config(sys.argv[2]);observe(sys.argv[2],combined=True)
        elif len(sys.argv)==4 and sys.argv[1]=='sa-combined-legal-plan':legal_plan(sys.argv[2],sys.argv[3],combined=True)
        elif len(sys.argv)==3 and sys.argv[1]=='sa-combined-https-seed':combined_https_seed(sys.argv[2])
        elif len(sys.argv)==3 and sys.argv[1]=='sa-combined-legal-downloads':check_legal_downloads(sys.argv[2],combined=True)
        elif len(sys.argv)==4 and sys.argv[1]=='sa-combined-legal-report':legal_report(sys.argv[2],sys.argv[3],combined=True)
        else:raise ValueError('expected metadata-only stage or graph')
    except (ValueError,OSError,subprocess.CalledProcessError) as e:sys.exit('REFUSED: '+str(e))

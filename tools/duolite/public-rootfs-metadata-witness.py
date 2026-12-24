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
                need(name!=g['DC_SATURN_LEGAL_WORKFLOW'] or h==g['DC_SATURN_LEGAL_WORKFLOW_SHA'],'unreviewed DC/Saturn legal workflow hash')
                need(name!=g['DC_SATURN_COMPILE_WORKFLOW'] or h==g['DC_SATURN_COMPILE_WORKFLOW_SHA'],'unreviewed DC/Saturn compile workflow hash')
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
FIVE_SA_LOCK='tools/duolite/five-sa-integrated-lock.json'
FIVE_SA_RIGHTS='docs/DUOLITE-PUBLIC-FIVE-SA-INTEGRATED-RIGHTS.json'
FIVE_SA_CONTROL_EXCLUSIONS={
    FIVE_SA_LOCK,g['LOCK'],'tools/duolite/qt6121-common-sdk/public-compile-lock.json',
    'tools/duolite/qt6121-common-sdk/public-graph-lock.json','tools/sm7750/public-common-build-lock.json',
    *('tools/duolite/public-sa-locks/'+n+'.json' for n in
      ('bananads','gbads','kyuhachi','easyrpg','duckstation-legacy','ppsspp-sa','ppsspp-sa-vulkan','armsx2','superdrastic')),
    *('tools/duolite/public-sa-source-plans/'+n+'.json' for n in
      ('bananads','gbads','kyuhachi','easyrpg','duckstation-legacy','ppsspp-sa','ppsspp-sa-vulkan','armsx2','superdrastic')),
}
def integrated_bound(work):
    work=Path(work).resolve(strict=True)
    info=verify_source(work);src=work/'source'
    lock_file=g['safe_file'](src,FIVE_SA_LOCK);lock=json.loads(lock_file.read_text())
    rights_file=g['safe_file'](src,FIVE_SA_RIGHTS);rights=json.loads(rights_file.read_text())
    inv=json.loads(g['safe_file'](work,'witness-source-inventory.json').read_text())
    bound=[row for row in inv if row[0] not in FIVE_SA_CONTROL_EXCLUSIONS]
    need(lock.get('schema')=='duolite-public-five-sa-integrated-lock-v1' and
         lock.get('scope')=='isolated-owner-clean-five-sa-development-root-only' and
         lock.get('repository')==ROOT_REPO and lock.get('buildroot_commit')==g['BUILDROOT'] and
         lock.get('source_inventory_sha256')==digest(canon(bound)) and lock.get('source_entry_count')==len(bound) and
         lock.get('workflow_sha256')==info['workflow_sha256'] and set(lock['workflow_sha256'])==g['WORKFLOW_PATHS'] and
         lock.get('rights_sha256')==g['file_digest'](rights_file) and
         lock.get('download_graph_sha256')==SA_COMBINED_GRAPH_SHA256 and
         lock.get('package_count')==201 and lock.get('download_count')==168,
         'integrated exact source/rights/graph lock does not match')
    flags={'runtime_supported':False,'redistribution_admitted':False,'bootable_image':False,
           'ota_admitted':False,'physical_device_admitted':False,'proprietary_engine_included':False}
    need(all(lock.get(k) is v and rights.get(k) is v for k,v in flags.items()) and
         rights.get('schema')=='duolite-public-five-sa-integrated-rights-v1' and rights.get('scope')==lock['scope'] and
         rights.get('repository')==ROOT_REPO and rights.get('buildroot_commit')==g['BUILDROOT'] and
         rights.get('source_review')=='reviewed' and rights.get('omitted_payloads_review')=='reviewed',
         'integrated development-only source rights missing')
    for key,expected in {
        'target_install_candidates':['bananads','banana-kyuhachi','duo-easyrpg-player'],
        'inert_source_compile_only':['banana-gbads','banana-duckstation-legacy']}.items():
        need(lock.get(key)==rights.get(key)==expected,'unexpected integrated install selection')
    need(len(rights.get('packages',{}))==201,'incomplete integrated source rights matrix')
    for notice in rights['source_notices']:g['safe_file'](src,notice)
    prior=rights['actual_legal_witness']
    need(prior.get('run_id')==51601434625 and prior.get('graph_sha256')==SA_COMBINED_GRAPH_SHA256 and
         prior.get('notices_count')==440 and prior.get('added_notices_count')==61 and not prior.get('errors') and
         prior.get('legal_target_final_message_observed') is True and prior.get('exit_code_emitted') is False and
         lock.get('legal_witness_sha256')==digest(canon(prior)),
         'integrated actual legal witness identity changed')
    return info,lock,rights,g['file_digest'](lock_file)
def integrated_admit(work,commit):
    work=Path(work).resolve(strict=True)
    info,lock,rights,sha=integrated_bound(work)
    need(info['commit']==commit,'integrated exact commit mismatch')
    mark=work/'five-sa-integrated-admission.json'
    with mark.open('xb') as f:f.write(canon({'source':info,'lock_sha256':sha,'scope':lock['scope']}))
    print('SA_INTEGRATED_SOURCE_LOCK '+canon({'source_entry_count':lock['source_entry_count'],
        'source_inventory_sha256':lock['source_inventory_sha256'],'rights_sha256':lock['rights_sha256'],
        'scope':lock['scope']}).decode(),flush=True)
def integrated_mode(work):
    work=Path(work).resolve(strict=True);marker=work/'five-sa-integrated-admission.json'
    if not os.path.lexists(marker):return False
    info,lock,rights,sha=integrated_bound(work)
    need(json.loads(g['safe_file'](work,marker.name).read_text())=={'source':info,'lock_sha256':sha,'scope':lock['scope']},
         'integrated admission marker changed')
    return True
def integrated_graph_rights(work,plan):
    if not integrated_mode(work):return
    _,_,rights,_=integrated_bound(work)
    need(set(plan)==set(rights['packages']),'integrated rights package set changed')
    for k,v in plan.items():
        r=rights['packages'][k]
        need(r.get('status')=='reviewed' and r.get('version')==v['version'] and r.get('licenses')==v['licenses'] and
             r.get('archives')==v['downloads'] and r.get('declared_license_files')==v['license_files'] and
             isinstance(r.get('basis'),str) and r['basis'].strip() and
             isinstance(r.get('obligations'),str) and r['obligations'].strip(),
             'integrated exact package source rights changed '+k)
def combined_prepare(work):
    import re
    work=Path(work).resolve(strict=True);verify_source(work)
    config=g['safe_file'](work,'out/.config')
    text=config.read_text()
    need('BR2_BANANA_DUOLITE_OWNER_CLEAN_ROOT=y' in text.splitlines(),'wrong combined owner-clean base')
    install=integrated_mode(work)
    for key in sorted(SA_COMBINED_FLAGS):
        value=('# '+key+' is not set\n' if install and key=='BR2_BANANA_DUOLITE_BANANADS_PACKAGE_ONLY' else key+'=y\n')
        text=re.sub(r'^(?:# )?'+key+r'(?:=.*| is not set)\n','',text,flags=re.M)+value
    config.write_text(text)
def combined_config(work):
    work=Path(work).resolve(strict=True)
    lines=set(g['safe_file'](work,'out/.config').read_text().splitlines())
    install=integrated_mode(work)
    pkg_only='BR2_BANANA_DUOLITE_BANANADS_PACKAGE_ONLY'
    need(all(key+'=y' in lines for key in SA_COMBINED_FLAGS-{pkg_only}) and
         ((pkg_only+'=y' in lines) != install),'combined SA package configuration missing or unexpected install mode')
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
def combined_sdk_extract_proof(work):
    """Only the exact prebuilt SDK extraction is permitted during legal-info."""
    import tarfile
    prefix='aarch64--glibc--stable-2025.08-1'
    archive=g['safe_file'](work/'dl','toolchain-external-bootlin/'+prefix+'.tar.xz')
    expected_sha='dfb47eee874eef9e8a7fc042eee4e0a183f444b6bcde6a82fef8f009918389c9'
    need(archive.stat().st_size==91735136 and g['file_digest'](archive)==expected_sha,
         'unexpected combined extracted SDK archive')
    # Pinned Buildroot pkg-toolchain-external.mk POST_EXTRACT_HOOK moves
    # tar --strip-components=1 --exclude usr/lib/locale/* into host/opt/ext-toolchain.
    # The actual named legal-info witness reproduced all 5346 entries and no
    # configure/build/install stamps. Do not execute anything from this SDK.
    host=work/'out/host';sdk=host/'opt/ext-toolchain'
    need(host.is_dir() and host.resolve(strict=True)==host and
         (host/'opt').is_dir() and (host/'opt').resolve(strict=True)==host/'opt' and
         sdk.is_dir() and sdk.resolve(strict=True)==sdk,
         'missing/unsafe combined exact SDK extraction')
    need({x.name for x in host.iterdir()}=={'opt'} and {x.name for x in (host/'opt').iterdir()}=={'ext-toolchain'},
         'unexpected host payload outside exact SDK extraction')
    expected={}
    with tarfile.open(archive,'r|xz') as tar:
        for m in tar:
            if m.name==prefix:
                need(m.isdir(),'unexpected SDK archive root');continue
            need(m.name.startswith(prefix+'/'),'unexpected SDK archive prefix')
            rel=m.name[len(prefix)+1:]
            need(g['path_ok'](rel) and rel not in expected,'duplicate/unsafe SDK member')
            need(not rel.split('/')[0].startswith('.'),'unexpected hidden top-level SDK member')
            need(not rel.startswith('usr/lib/locale/'),'unexpected excluded SDK locale payload')
            q=sdk/rel
            # All archive parent directories must be real, not symlink aliases.
            need(q.parent.resolve(strict=True)==q.parent and q.parent.is_relative_to(sdk),'unsafe SDK member parent')
            st=q.lstat()
            if m.isdir():
                need(stat.S_ISDIR(st.st_mode),'SDK directory differs '+rel)
                expected[rel]={'type':'directory'}
            elif m.issym():
                need(stat.S_ISLNK(st.st_mode) and os.readlink(q)==m.linkname and not m.linkname.startswith('/'),
                     'SDK symlink differs '+rel)
                expected[rel]={'type':'symlink','target':m.linkname}
            elif m.isfile():
                need(stat.S_ISREG(st.st_mode) and st.st_size==m.size,'SDK file metadata differs '+rel)
                with tar.extractfile(m) as f:h=hashlib.file_digest(f,'sha256').hexdigest()
                need(g['file_digest'](q)==h,'SDK file bytes differ '+rel)
                expected[rel]={'type':'file','bytes':m.size,'sha256':h}
            elif m.islnk():
                need(m.linkname.startswith(prefix+'/') and stat.S_ISREG(st.st_mode),'SDK hardlink differs '+rel)
                target=m.linkname[len(prefix)+1:]
                need(g['path_ok'](target),'unsafe SDK hardlink target')
                expected[rel]={'type':'hardlink','target':target}
            else:raise ValueError('unexpected SDK archive member type '+rel)
    for rel,row in expected.items():
        if row['type']=='hardlink':
            target=row['target']
            need(target in expected and expected[target]['type']=='file','SDK hardlink target not exact regular archive member')
            q=sdk/rel;t=sdk/target
            need(t.is_file() and not t.is_symlink() and q.stat().st_ino==t.stat().st_ino and
                 q.stat().st_dev==t.stat().st_dev,'SDK hardlink identity differs '+rel)
    seen={x.relative_to(sdk).as_posix() for x in sdk.rglob('*')}
    need(seen==set(expected),'unexpected or missing extracted SDK files')
    counts={k:sum(x['type']==k for x in expected.values()) for k in ('directory','file','symlink','hardlink')}
    need(counts=={'directory':283,'file':4953,'symlink':103,'hardlink':7},'unexpected extracted SDK inventory count')
    print('SA_COMBINED_SDK_EXTRACT '+canon({'archive_sha256':expected_sha,'inventory_sha256':digest(canon(expected)),
        'counts':counts,'scope':'exact prebuilt toolchain archive extraction; no compiler execution or target installation'}).decode(),flush=True)
def combined_output_guard(work):
    for name in ('target','images','staging'):
        path=work/'out'/name
        need(not path.is_symlink() and (not path.exists() or not any(x.is_file() or x.is_symlink() for x in path.rglob('*'))),'combined legal witness produced install/build payload '+name)
    forbidden_stamps={'.stamp_configured','.stamp_built','.stamp_target_installed','.stamp_staging_installed','.stamp_host_installed','.stamp_images_installed'}
    build=work/'out/build'
    need(not any(f.name in forbidden_stamps for f in build.glob('*/*')),'combined legal witness unexpectedly configured, compiled or installed a package')
    combined_sdk_extract_proof(work)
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
    if combined:
        integrated_graph_rights(work,plan)
        if integrated_mode(work):
            actual=json.loads(g['safe_file'](work,'show-info.json').read_text())
            install={'bananads':True,'banana-kyuhachi':True,'duo-easyrpg-player':True,
                     'banana-gbads':False,'banana-duckstation-legacy':False}
            need(all(actual[k]['install_target'] is wanted and actual[k]['install_staging'] is False and
                     actual[k]['install_images'] is False for k,wanted in install.items()),'unexpected integrated target install profile')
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
            if combined:manifests[name]['canonical_sorted_rows_sha256']=digest(canon(sorted(rows[1:])))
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
        receipt=json.loads(g['safe_file'](work,'legal-witness-plan.json').read_text())
        actual={x['path']:x['sha256'] for x in notices}
        expected=receipt['new_package_notices']
        need(all(actual.get(path)==h for path,h in expected.items()),'combined actual new package notice bytes incomplete or changed')
        print('SA_COMBINED_ACTUAL_NOTICES '+canon({'count':len(expected),'sha256':digest(canon(expected)),'scope':'actual legal witness; no distribution approval'}).decode())
    report={'scope':'source-only legal observation; no rights or build approval','exit_code':int(rc),'log_sha256':g['file_digest'](work/'legal-info.log'),'readme_sha256':digest(readme.encode()),'warnings_sha256':digest(canon(warnings)),'errors':errors,'warnings':warnings,'manifests':manifests,'notices_count':len(notices),'notices_sha256':digest(canon(notices))}
    print('LEGAL_WITNESS_RESULT '+canon(report).decode())
    need(int(rc)==0 and readme and len(manifests)==2 and all(x['rows']>0 for x in manifests.values()) and notices and not any(errors.values()),'legal witness incomplete or unresolved ERROR; no approval')
    if combined:
        combined_output_guard(work)
        if integrated_mode(work):
            _,lock,rights,_=integrated_bound(work);prior=rights['actual_legal_witness']
            need(report['notices_count']==prior['notices_count'] and report['notices_sha256']==prior['notices_sha256'] and
                 report['warnings_sha256']==prior['warnings_sha256'] and
                 all({k:v for k,v in manifests[name].items() if k!='sha256'}==expected
                     for name,expected in prior['manifest_rows'].items()),
                 'integrated repeated legal receipt differs from actual reviewed notice/manifest/warning evidence')
            with (work/'five-sa-integrated-legal.json').open('xb') as f:f.write(canon(report))
            print('PASS exact repeated integrated legal receipt and SDK extraction; compile/install gate now eligible',flush=True)
def integrated_build_check(work):
    work=Path(work).resolve(strict=True)
    need(integrated_mode(work),'integrated compile admission missing')
    check_legal_downloads(work,combined=True)
    _,lock,rights,_=integrated_bound(work);prior=rights['actual_legal_witness']
    r=json.loads(g['safe_file'](work,'five-sa-integrated-legal.json').read_text())
    need(r['exit_code']==0 and not any(r['errors'].values()) and r['notices_count']==prior['notices_count'] and
         r['notices_sha256']==prior['notices_sha256'] and r['warnings_sha256']==prior['warnings_sha256'] and
         all({k:v for k,v in r['manifests'][n].items() if k!='sha256'}==x for n,x in prior['manifest_rows'].items()),
         'integrated compile requires actual repeated exact legal receipt')
    combined_output_guard(work)
    print('PASS integrated development-only precompile gate; no firmware, boot, runtime or release',flush=True)
if __name__=='__main__':
    try:
        if len(sys.argv)==6 and sys.argv[1]=='stage':stage(*sys.argv[2:])
        elif len(sys.argv)==3 and sys.argv[1]=='graph':observe(sys.argv[2])
        elif len(sys.argv)==4 and sys.argv[1]=='legal-plan':legal_plan(sys.argv[2],sys.argv[3])
        elif len(sys.argv)==3 and sys.argv[1]=='legal-downloads':check_legal_downloads(sys.argv[2])
        elif len(sys.argv)==4 and sys.argv[1]=='legal-report':legal_report(sys.argv[2],sys.argv[3])
        elif len(sys.argv)==4 and sys.argv[1]=='sa-integrated-admit':integrated_admit(sys.argv[2],sys.argv[3])
        elif len(sys.argv)==3 and sys.argv[1]=='sa-integrated-build-check':integrated_build_check(sys.argv[2])
        elif len(sys.argv)==3 and sys.argv[1]=='sa-combined-prepare':combined_prepare(sys.argv[2])
        elif len(sys.argv)==3 and sys.argv[1]=='sa-combined-graph':
            combined_config(sys.argv[2]);observe(sys.argv[2],combined=True)
        elif len(sys.argv)==4 and sys.argv[1]=='sa-combined-legal-plan':legal_plan(sys.argv[2],sys.argv[3],combined=True)
        elif len(sys.argv)==3 and sys.argv[1]=='sa-combined-https-seed':combined_https_seed(sys.argv[2])
        elif len(sys.argv)==3 and sys.argv[1]=='sa-combined-legal-downloads':check_legal_downloads(sys.argv[2],combined=True)
        elif len(sys.argv)==4 and sys.argv[1]=='sa-combined-legal-report':legal_report(sys.argv[2],sys.argv[3],combined=True)
        else:raise ValueError('expected metadata-only stage or graph')
    except (ValueError,OSError,subprocess.CalledProcessError) as e:sys.exit('REFUSED: '+str(e))

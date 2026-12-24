#!/usr/bin/env python3
"""Seven source-built SA owner-clean development qualification, never firmware."""
import csv,hashlib,json,os,re,runpy,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'public-rootfs-metadata-witness.py'));g=M['g'];need=g['need'];canon=g['canon'];digest=g['digest'];safe=g['safe_file']
P=runpy.run_path(str(HERE/'gpu-sa-development-plan.py'));S=runpy.run_path(str(HERE/'gpu-sa-integrated-sealed.py'))
GRAPH='ee93a2d37ee2b270fe0acaf1107aeea411472e2948eb6ae86094898aca33e570'
COUNT=213; ARCHIVES=182; SCOPE='isolated-owner-clean-gpu-sa-development-root-only'
LOCK='tools/duolite/gpu-sa-integrated-lock.json'; RIGHTS='docs/DUOLITE-PUBLIC-GPU-SA-INTEGRATED-RIGHTS.json'
PRIVATE=('BR2_PACKAGE_BANANA_GBADS_PRIVATE_CANDIDATE_INSTALL','BR2_PACKAGE_BANANA_DUCKSTATION_LEGACY_PRIVATE_CANDIDATE_INSTALL')
FLAGS=P['FLAGS']+P['FIVE']+PRIVATE
GPU_NEW={'banana-armsx2','banana-armsx2-shaderc','banana-ppsspp-sa202','banana-sdl3','banana-sdl3-ttf','ffmpeg','fontconfig','libpcap','libudev-zero','libzip','lz4','webp'}
NO_RUNTIME={'runtime_admitted':False,'redistribution_admitted':False,'bootable_image':False,'ota_admitted':False,'full_card_drm_admitted':False,'assets_bundled':False,'lsfg_dll_bundled':False}
# The first reviewed legal receipt contains five Buildroot-generated local
# origin strings with the actual public runner's absolute work directory.
# These five path cells alone are host-dependent; all remaining cells, source
# archives, graph, notices and warnings retain their reviewed exact identity.
LEGAL_MANIFEST_REFERENCE_WORK=Path('/home/runner/work/_temp/duolite-public-seven-sa')
LEGAL_MANIFEST_LOCAL_ORIGINS={
    'banana-armsx2':('file://','armsx2-source-cache','armsx2-source-cache'),
    'banana-ui':('','source/buildroot/../ui','source/ui'),
    'bananad':('','source/buildroot/../system/bananad','source/system/bananad'),
    'libretro-kairo98':('','source/buildroot/../system/kairo98','source/system/kairo98'),
    'retroarch-glsl-shaders':('','source/buildroot/../system/retroarch-shaders','source/system/retroarch-shaders'),
}
def obj(w,n):return json.loads(safe(w,n).read_text())
def put(w,n,x):
    with (w/n).open('xb') as f:f.write(canon(x))
def prepare(w):
    M['verify_source'](w);p=safe(w,'out/.config');s=p.read_text();need('BR2_BANANA_DUOLITE_OWNER_CLEAN_ROOT=y' in s.splitlines(),'wrong base')
    for k in sorted(set(FLAGS)|{'BR2_BANANA_DUOLITE_BANANADS_PACKAGE_ONLY'}):
        s=re.sub(r'^(?:# )?'+k+r'(?:=.*| is not set)\n','',s,flags=re.M)+(k+'=y\n' if k in FLAGS else '# '+k+' is not set\n')
    p.write_text(s)
def archives(graph):
    a={}
    for k,v in graph.items():
        for x in v['downloads']:
            if x['sha256'] is None:
                need(k in ('banana-ui','bananad'),'unexpected local source');continue
            key=v['dl_dir']+'/'+x['source'];h=x['sha256'];need(g['path_ok'](key) and key.count('/')==1 and g['DIGEST'].fullmatch(h) and a.get(key,h)==h,'bad archive identity');a[key]=h
    need(len(a)==ARCHIVES,'wrong source archive count');return a
def prior_notices(w,graph):
    src=w/'source';raw=obj(w,'show-info.json');br=w/'buildroot'
    root=obj(src,'docs/DUOLITE-PUBLIC-SOURCE-RIGHTS.json')['packages']; candidates=[obj(src,'docs/DUOLITE-PUBLIC-SA-RIGHTS/'+n+'.json')['packages'] for n in ('armsx2','ppsspp-sa-vulkan','bananads','kyuhachi','easyrpg','gbads','duckstation-legacy')]
    added=set(graph)-set(root)
    need(added==GPU_NEW|M['SA_COMBINED_NEW_PACKAGES'],'unexpected new package set')
    notices={}
    for name in sorted(added):
        v=graph[name];a={x['source']:x['sha256'] for x in v['downloads']}
        old=[r[name]['evidence'] for r in candidates if name in r and r[name]['status']=='reviewed' and r[name]['evidence'].get('declared_version')==v['version'] and r[name]['evidence'].get('declared_license')==v['licenses'] and r[name]['evidence'].get('archives')==a]
        need(old,'no prior exact source evidence '+name)
        for n in v['license_files']:
            h=g['hash_declarations'](raw[name],n,br,src);need(any((r.get('notice_sha256') or r.get('notices',{})).get(n)==h for r in old),'prior exact notice differs '+name+'/'+n)
            host=name.startswith('host-');rel=('host-licenses/' if host else 'licenses/')+(name[5:] if host else name)+'-'+v['version']+'/'+n
            need(g['path_ok'](rel) and rel not in notices,'duplicate notice identity');notices[rel]=h
    return notices
def config_check(w):
    cfg=safe(w,'out/.config');lines=set(cfg.read_text().splitlines())
    need(all(k+'=y' in lines for k in FLAGS) and not any(k+'=y' in lines for k in P['DENY']+('BR2_PACKAGE_DRASTIC','BR2_PACKAGE_SUPERDRASTIC','BR2_PACKAGE_DUO_SUPERDRASTIC_WITNESS','BR2_PACKAGE_HOST_GENIMAGE')),'missing explicit install flag or forbidden runtime/firmware')
    return cfg
def graph(w):
    identity=M['verify_source'](w);cfg=config_check(w)
    plan=P['plan'](w/'source',w/'buildroot',cfg,safe(w,'show-info.json'),w/'armsx2-source-cache',w/'dl',True);v=plan['graph'];need(plan['graph_sha256']==GRAPH and plan['package_count']==COUNT and plan['download_count']==ARCHIVES and not plan['contains_host_cmake'],'actual hosted graph differs')
    receipt={'source':identity,'download_graph_sha256':GRAPH,'archives':archives(v),'new_package_notices':prior_notices(w,v),'scope':'seven-SA source-only legal observation; no build approval'}
    put(w,'seven-graph.json',v);put(w,'seven-plan.json',receipt)
    print('SEVEN_SA_GRAPH '+canon({'graph_sha256':GRAPH,'packages':COUNT,'archives':ARCHIVES,'prior_notices':len(receipt['new_package_notices']),'prior_notice_sha256':digest(canon(receipt['new_package_notices']))}).decode(),flush=True)
def plan_checked(w):
    identity=M['verify_source'](w);config_check(w);graph=obj(w,'seven-graph.json');p=obj(w,'seven-plan.json');need(digest(canon(graph))==GRAPH and len(graph)==COUNT and p['source']==identity and p['download_graph_sha256']==GRAPH and p['archives']==archives(graph) and p['new_package_notices']==prior_notices(w,graph),'seven source plan changed');return graph,p
def cache(w):
    _,p=plan_checked(w);c=w/'armsx2-source-cache';n=P['ARMS_NAME'];need(c.resolve(strict=True)==c and {x.name for x in c.iterdir()}=={n},'unexpected generated ARMS cache');a=safe(c,n);need(a.stat().st_size==70041600 and g['file_digest'](a)==P['ARMS_SHA']==p['archives']['banana-armsx2/'+n],'ARMS filtered archive differs')
def transports(w):
    graph,p=plan_checked(w);S=runpy.run_path(str(HERE/'public-sa-gate.py'))
    reviewed={**M['SA_COMBINED_GNU_HTTPS'],**S['SOURCE_ONLY_HTTPS'],**S['PPSSPP_VULKAN_XIPH_HTTPS']}
    result={}
    for v in graph.values():
        for x in v['downloads']:
            key=v['dl_dir']+'/'+x['source']
            if key in reviewed and x['uris']==[reviewed[key][0]]:
                need(x['sha256']==reviewed[key][3]==p['archives'][key],'transport hash mismatch');result[key]=reviewed[key]
    # Explicitly reuse only already verified GNU/SA HTTPS transports in this exact graph.
    need(all(not any(u.startswith('https+https://ftpmirror.gnu.org/') for u in x['uris']) or v['dl_dir']+'/'+x['source'] in result for v in graph.values() for x in v['downloads']),'unreviewed GNU mirror')
    need(len(result)==17,'unexpected exact transport selection');return result
def seed(w):
    cache(w);expected=transports(w);dl=w/'dl';need(dl.resolve(strict=True)==dl and not any(dl.iterdir()),'cold sources required');rows=[]
    for key,(_,url,size,h) in sorted(expected.items()):
        p=dl/key;p.parent.mkdir(mode=0o700);tmp=p.parent/'.verified-https.part'
        raw=subprocess.check_output(['curl','--fail','--silent','--show-error','--proto','=https','--proto-redir','=https','--max-redirs','0','--connect-timeout','20','--max-time','300','--output',str(tmp),'--write-out','%{http_code}\n%{url_effective}\n%{size_download}\n%{redirect_url}\n',url],text=True)
        need(raw==f'200\n{url}\n{size}\n\n' and tmp.stat().st_size==size and g['file_digest'](tmp)==h,'reviewed HTTPS source differs '+key);tmp.rename(p);rows.append([key,url,size,h])
    put(w,'seven-https.json',rows)
def downloads(w):
    cache(w);_,p=plan_checked(w);expected=transports(w)
    need(obj(w,'seven-https.json')==[[k,v[1],v[2],v[3]] for k,v in sorted(expected.items())],'transport witness differs')
    for key,h in sorted(p['archives'].items()):
        f=safe(w/'dl',key);need(g['file_digest'](f)==h,'source bytes differ '+key);print('SEVEN_SA_ARCHIVE '+canon({'key':key,'sha256':h,'bytes':f.stat().st_size}).decode())
    print('SEVEN_SA_DOWNLOADS '+canon({'count':len(p['archives']),'sha256':digest(canon(p['archives']))}).decode())
def installed_notice_map(w,graph,actual):
    out={};prefix='usr/share/licenses/duolite-gpu-sa/'
    for name,dest in {'banana-ppsspp-sa202':'ppsspp-sa202','banana-armsx2':'armsx2','banana-sdl3':'libSDL3.so.0','banana-sdl3-ttf':'libSDL3_ttf.so.0','banana-armsx2-shaderc':'armsx2-shaderc'}.items():
        v=graph[name]
        for n in v['license_files']:
            source='licenses/'+name+'-'+v['version']+'/'+n;need(source in actual,'missing installed source notice '+source);out[prefix+dest+'/'+n]=actual[source]
    src=w/'source'; extra=obj(src,'buildroot/board/duolite/gpu-sa-development/ppsspp-notices.json');build=w/'out/build'/('banana-ppsspp-sa202-'+graph['banana-ppsspp-sa202']['version'])
    for n,r in extra.items():
        p=safe(build,n);need(p.stat().st_size==r['bytes'] and g['file_digest'](p)==r['sha256'],'PPSSPP extra source notice mismatch '+n);out[prefix+'ppsspp-sa202/'+n]=r['sha256']
    need(len(extra)==41,'wrong PPSSPP extra notice count')
    # Exact installed five-SA notice paths from existing source recipes.
    for rel,pkg,n in (
        ('usr/share/licenses/duolite-bananads/BANANADS-LICENSE','bananads','bananads/LICENSE'),
        ('usr/share/licenses/duolite-bananads/MELONDS-LICENSE','bananads','melonds/LICENSE'),
        ('usr/share/licenses/duolite-easyrpg/PLAYER-COPYING','duo-easyrpg-player','COPYING'),
        ('usr/share/licenses/duolite-easyrpg/LIBLCF-COPYING','duo-easyrpg-liblcf','COPYING')):
        out[rel]=actual['licenses/'+pkg+'-'+graph[pkg]['version']+'/'+n]
    kh='usr/lib/banana/kyuhachix/runtime-0.8.1-duolite/licenses/'
    for rel,n in {'LICENSE':'LICENSE','NOTICE.md':'NOTICE.md','licenses/FluidSynth_AUTHORS.txt':'FluidSynth_AUTHORS.txt','licenses/FluidSynth_LICENSE_LGPL-2.1.txt':'FluidSynth_LICENSE_LGPL-2.1.txt','res/fonts/menu/LICENSE_Galmuri_OFL.md':'Galmuri-OFL.md','res/fonts/menu/OFL_MGalmuri.txt':'MGalmuri-OFL.txt','legacy/work_t52i/shinonome16_LICENSE.txt':'Shinonome-LICENSE.txt'}.items():
        out[kh+n]=actual['licenses/banana-kyuhachi-'+graph['banana-kyuhachi']['version']+'/kyuhachi-x-0.8.1-linux/'+rel]
    for pkg,dest in (('banana-gbads','gbads'),('banana-gbads-mgba','gbads-mgba'),('banana-duckstation-legacy','duckstation-legacy')):
        for n in graph[pkg]['license_files']:
            out['usr/share/licenses/duo-native-candidates/'+dest+'/'+n]=actual['licenses/'+pkg+'-'+graph[pkg]['version']+'/'+n]
    return out
def legal_manifest_rows(w,name,rows):
    """Canonicalize exactly the five previously reviewed local origin cells.

    The real observed rows are still logged. Never replace a generic path
    prefix, resolve a foreign workspace or normalize dependency/license data.
    The exact source, ARMS cache and archive closures are checked separately by
    downloads()/plan_checked() before this legal receipt is constructed.
    """
    need(name in ('manifest.csv','host-manifest.csv'),'unexpected legal manifest')
    if name=='host-manifest.csv':return rows
    w=Path(w);need(w.is_absolute() and w.resolve(strict=True)==w,'noncanonical actual legal workspace')
    checked=[];seen=set()
    for original in rows:
        need(type(original) is list and original and all(type(x)is str for x in original),'bad actual manifest row')
        row=list(original);package=row[0]
        if package in LEGAL_MANIFEST_LOCAL_ORIGINS:
            scheme,suffix,resolved=LEGAL_MANIFEST_LOCAL_ORIGINS[package];actual=w/suffix
            need(package not in seen and len(row)==7 and row[5]==scheme+str(actual) and
                 actual.is_dir() and actual.resolve(strict=True)==w/resolved,
                 'actual reviewed local manifest origin differs: '+package)
            row[5]=scheme+str(LEGAL_MANIFEST_REFERENCE_WORK/suffix);seen.add(package)
        checked.append(row)
    need(seen==set(LEGAL_MANIFEST_LOCAL_ORIGINS),'reviewed local manifest row set differs')
    return checked
def legal(w,rc):
    downloads(w);graph,p=plan_checked(w);out=w/'out/legal-info';readme=safe(out,'README').read_text(errors='replace');log=safe(w,'legal-info.log').read_text(errors='replace')
    traces={'readme':readme,'log':log};errors={k:sorted(x.strip() for x in v.splitlines() if x.strip().startswith('ERROR:')) for k,v in traces.items()};warnings={k:sorted(x.strip() for x in v.splitlines() if x.strip().startswith('WARNING:')) for k,v in traces.items()}
    print('SEVEN_SA_LEGAL_DIAGNOSTICS '+canon({'errors':errors,'warnings':warnings}).decode(),flush=True)
    need(rc==0 and readme and not any(errors.values()),'actual legal-info failed')
    manifests={}
    for n in ('manifest.csv','host-manifest.csv'):
        rows=list(csv.reader(safe(out,n).open(newline='',encoding='utf-8')));need(len(rows)>1 and rows[0][0].strip().upper()=='PACKAGE','wrong legal manifest');manifests[n]={'rows':len(rows)-1,'canonical_sorted_rows_sha256':digest(canon(sorted(legal_manifest_rows(w,n,rows[1:]))))}
        for row in rows[1:]:print('SEVEN_SA_MANIFEST '+canon({'manifest':n,'row':row}).decode())
    actual={}
    for d in ('licenses','host-licenses'):
        for path in sorted((out/d).rglob('*')):
            need(not path.is_symlink(),'generated notice symlink')
            if path.is_file():
                rel=path.relative_to(out).as_posix();h=g['file_digest'](safe(out,rel));actual[rel]=h;print('SEVEN_SA_NOTICE '+canon({'path':rel,'sha256':h,'bytes':path.stat().st_size}).decode())
    need(actual and all(actual.get(k)==v for k,v in p['new_package_notices'].items()),'actual added notice mismatch')
    installed=installed_notice_map(w,graph,actual)
    M['combined_output_guard'](w)
    r={'scope':'seven-SA source-only legal observation; no build approval','exit_code':rc,'download_graph_sha256':GRAPH,'errors':errors,'warnings':warnings,'manifests':manifests,'notice_count':len(actual),'notice_sha256':digest(canon(actual)),'installed_notice_sha256s':installed,'added_notices_sha256':digest(canon(p['new_package_notices']))}
    put(w,'gpu-sa-integrated-legal.json',r);print('SEVEN_SA_LEGAL_RESULT '+canon(r).decode(),flush=True)
def admission(w):
    # No build admission exists until a subsequent exact reviewed rights+lock
    # is introduced after actual combined legal witness.
    identity=M['verify_source'](w);src=w/'source';lock=obj(src,LOCK);rights=obj(src,RIGHTS);inv=obj(w,'witness-source-inventory.json');rows=[x for x in inv if x[0] not in M['FIVE_SA_CONTROL_EXCLUSIONS']|{LOCK}]
    need(lock.get('schema')=='duolite-public-gpu-sa-integrated-lock-v1' and rights.get('schema')=='duolite-public-gpu-sa-integrated-rights-v1' and lock.get('scope')==rights.get('scope')==SCOPE and lock.get('repository')==M['ROOT_REPO'] and lock.get('buildroot_commit')==g['BUILDROOT'],'wrong integrated GPU scope')
    need(all(lock.get(k)is v and rights.get(k)is v for k,v in NO_RUNTIME.items()) and lock.get('rights_sha256')==g['file_digest'](safe(src,RIGHTS)) and lock.get('download_graph_sha256')==rights.get('download_graph_sha256')==GRAPH and lock.get('package_count')==COUNT and lock.get('download_count')==ARCHIVES,'wrong reviewed source/rights/graph')
    need(lock.get('source_entry_count')==len(rows) and lock.get('source_inventory_sha256')==digest(canon(rows)) and lock.get('workflow_sha256')==identity['workflow_sha256'],'source/workflow lock changed')
    need(lock.get('engines')==rights.get('engines')==sorted(S['ENGINES']) and rights.get('seven_sa_install_candidates')==['banana-armsx2','banana-duckstation-legacy','banana-gbads','banana-kyuhachi','banana-ppsspp-sa202','bananads','duo-easyrpg-player'] and g['DIGEST'].fullmatch(lock.get('legal_witness_sha256','')),'missing exact seven-SA review')
    return lock,rights
def additional_private_notices(w,rights,verify_extracted=True):
    # Private GBADS installer copies exact additional archive license texts
    # not in Buildroot's narrow LICENSE_FILES. Prior actual source notices
    # and current .hash declarations independently bind them; recheck the
    # actual extracted combined sources before admission, then sealed bytes.
    src=w/'source';prior=obj(src,'docs/DUOLITE-PUBLIC-SA-RIGHTS/gbads.json')['packages']
    helper=runpy.run_path(str(safe(src,'buildroot/board/duolite/stage-native-sa-candidate.py')))
    expected={}
    for pkg,short in (('banana-gbads','gbads'),('banana-gbads-mgba','gbads-mgba')):
        r=prior[pkg]['evidence'];more=r['additional_pinned_archive_notices'];declared=r['notice_sha256']
        hashes=helper['notice_map'](short,src/'buildroot/package')
        need(hashes==dict(declared,**more) and not set(declared)&set(more),'private GBADS prior source notices differ')
        for rel,h in more.items():
            if verify_extracted:
                build=w/'out/build'/(pkg+'-'+r['declared_version']);f=safe(build,rel)
                need(g['file_digest'](f)==h,'actual extracted private GBADS notice differs '+rel)
            expected['usr/share/licenses/duo-native-candidates/'+short+'/'+rel]=h
    need(len(expected)==14 and rights.get('additional_private_installed_notice_sha256s')==expected,'private GBADS notice receipt differs')
    return expected
def build_check(w):
    lock,rights=admission(w);downloads(w);r=obj(w,'gpu-sa-integrated-legal.json');need(r.get('exit_code')==0 and not any(r['errors'].values()) and digest(canon(r))==lock['legal_witness_sha256'],'fresh exact reviewed legal receipt differs')
    extra=additional_private_notices(w,rights);base=r['installed_notice_sha256s'];need(not set(base)&set(extra) and set(base)|set(extra)==set(rights['installed_notice_paths']) and len(base)==135,'complete installed notice set differs')
    put(w,'gpu-sa-integrated-admission.json',{'scope':SCOPE,'lock_sha256':g['file_digest'](safe(w/'source',LOCK)),'source_inventory_sha256':lock['source_inventory_sha256']})
if __name__=='__main__':
    try:
        op=sys.argv[1];w=Path(sys.argv[2]).resolve(strict=True);need(op in ('prepare','graph','seed','downloads','legal','admission','build-check'),'unknown operation')
        if op=='legal':legal(w,int(sys.argv[3]))
        else:{'prepare':prepare,'graph':graph,'seed':seed,'downloads':downloads,'admission':admission,'build-check':build_check}[op](w)
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as e:sys.exit('REFUSED: '+str(e))

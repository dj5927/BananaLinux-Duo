#!/usr/bin/env python3
"""Public-only exact-source witness, or separately locked standalone package compile."""
import csv,hashlib,importlib.util,json,os,re,shlex,subprocess,sys,tarfile
from pathlib import Path,PurePosixPath
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('public_build_read_helpers',HERE/'public-build-gate.py')
g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
REPO='dj5927/BananaLinux-Duo'
SCOPE='public-source-sa-package-qualification-only'
WORKFLOW='.github/workflows/duolite-public-sa.yml'
B={
 'bananads':('bananads',{'BR2_PACKAGE_BANANADS':'y','BR2_BANANA_DUOLITE_BANANADS_NATIVE_PILOT':'y','BR2_BANANA_DUOLITE_BANANADS_PACKAGE_ONLY':'y'}),
 'easyrpg':('duo-easyrpg-player',{'BR2_PACKAGE_DUO_EASYRPG_PLAYER':'y'}),
 'kyuhachi':('banana-kyuhachi',{'BR2_PACKAGE_BANANA_KYUHACHI':'y'}),
 'gbads':('banana-gbads',{'BR2_PACKAGE_BANANA_GBADS':'y'}),
 'ppsspp-sa':('banana-ppsspp-sa202',{'BR2_PACKAGE_BANANA_PPSSPP_SA202':'y'}),
 'ppsspp-sa-vulkan':('banana-ppsspp-sa202',{'BR2_PACKAGE_BANANA_PPSSPP_SA202':'y','BR2_PACKAGE_BANANA_PPSSPP_SA202_VULKAN':'y'}),
 'duckstation-legacy':('banana-duckstation-legacy',{'BR2_PACKAGE_BANANA_DUCKSTATION_LEGACY':'y'}),
 'armsx2':('banana-armsx2',{'BR2_PACKAGE_BANANA_ARMSX2':'y','BR2_PACKAGE_BANANA_ARMSX2_SDL3_VULKAN':'y','BR2_PACKAGE_BANANA_ARMSX2_SHADERC':'y'}),
 'superdrastic':('duo-superdrastic-witness',{'BR2_PACKAGE_DUO_SUPERDRASTIC_WITNESS':'y'}),
}
LOCKS={k:'tools/duolite/public-sa-locks/'+k+'.json' for k in B}
PLANS={k:'tools/duolite/public-sa-source-plans/'+k+'.json' for k in B}
RIGHTS={k:'docs/DUOLITE-PUBLIC-SA-RIGHTS/'+k+'.json' for k in B}
PKGS={
 'bananads':['bananads'],'easyrpg':['duo-easyrpg-player','duo-easyrpg-liblcf'],
 'kyuhachi':['banana-kyuhachi'],'gbads':['banana-gbads','banana-gbads-mgba'],
 'ppsspp-sa':['banana-ppsspp-sa202','banana-sdl3','banana-sdl3-ttf'],
 'ppsspp-sa-vulkan':['banana-ppsspp-sa202','banana-sdl3','banana-sdl3-ttf'],
 'duckstation-legacy':['banana-duckstation-legacy'],
 'armsx2':['banana-armsx2','banana-armsx2-shaderc','banana-sdl3'],
 'superdrastic':['duo-superdrastic-witness'],
}
# Archive bytes independently witnessed previously from exact public source.
# Map package to exact download file -> (SHA256, normalized public URI).
# ARMSX2 is a distinct reviewed generated source archive, never a downloaded
# full upstream archive. Its actual file URI is admitted only in this lane.
ARMSX2_ARCHIVE='armsx2-28dba6071d25398032d830eda9ce3f675ac0e645-selected-source.tar'
ARMSX2_SHA='7be22824119ebe7509bb3ccbc6bb0545e7b10fba7d192331f488d8d71a195fd3'
ARMSX2_ORIGIN='derived:armsx2-reviewed-filtered-source'
SOURCE_FIRST={'armsx2','superdrastic','ppsspp-sa-vulkan'}
SOURCE_ONLY={'superdrastic','ppsspp-sa-vulkan'}  # these require additional explicit compile-only rights fields
PPSSPP_ENGINES={'ppsspp-sa','ppsspp-sa-vulkan'}
SUPERDRASTIC_ARCHIVE='superdrastic-38ddea84-source-only.tar.gz'
SUPERDRASTIC_SHA='ce9f01eb5465474e68e201464b2ef169dd7c6e4c4592576bdd41d47027d6cfd9'
SUPERDRASTIC_DIRECTORY='system/superdrastic-source'
SUPERDRASTIC_ORIGIN='repo-file:'+SUPERDRASTIC_DIRECTORY
SHADERC_NOTICE_SPLIT={
    'shaderc-2025.4.tar.gz':('','LICENSE'),
    'shaderc-glslang-7a47e2531cb334982b2a2dd8513dca0a3de4373d.tar.gz':('third_party/glslang/','LICENSE.txt'),
    'shaderc-spirv-headers-b824a462d4256d720bebb40e78b9eb8f78bbb305.tar.gz':('third_party/spirv-headers/','LICENSE'),
    'shaderc-spirv-tools-971a7b6e8d7740035bbff089bbbf9f42951ecfd5.tar.gz':('third_party/spirv-tools/','LICENSE'),
}
# None of these pins claim that all contained assets are redistributable.
PINS={
 'bananads':{
  'b735f96b3acf8bfaba12004c7a7d53a3e95d5355.tar.gz':('c8abb26cacaead1f86e0680981b1301224c0841e9dd923db257e9c36e3ca4a38','https://github.com/Bananalinux/SuperDrastic/archive'),
  '906e9ebb27da8c6a715cd7abab4abfe8a8d29427.tar.gz':('5edcd49fe593df24e47f29eb27636c8c4d3698dc21ac224697708a8fcd9ea262','https://github.com/melonDS-emu/melonDS/archive')},
 'duo-easyrpg-player':{'duo-easyrpg-player-409a0bff37f0049f93286ee2019d851301eb7506.tar.gz':('376a4130786c89af7a4deef52260686aec78af353c5b97c98850fdb937b4ff3b','https://github.com/EasyRPG/Player/archive/409a0bff37f0049f93286ee2019d851301eb7506')},
 'duo-easyrpg-liblcf':{'duo-easyrpg-liblcf-016847fb32496c167eba6b2494e7f7867c87b339.tar.gz':('4b4a29594e6f9763eeb098283ef6568f715558170f3ed3f2d0e64c13f7071551','https://github.com/EasyRPG/liblcf/archive/016847fb32496c167eba6b2494e7f7867c87b339')},
 'banana-kyuhachi':{'Kyuhachi-X-0.8.1-BananaOS-0.7.53-corresponding-source.tar.gz':('2af253f845b2a1c38f466a3f0588658c1a3cb33b624b58111256fcbd9aa0697a','https://github.com/dj5927/BananaLinux/releases/download/v0.7.53')},
 'banana-gbads':{'banana-gbads-2b7130a3b9499c699ca67a2714766ed409339a89.tar.gz':('bee16a6c3dc394b8a3bdc0e1e35267dcf934fb9331d45f4bcdb975dbff791262','https://github.com/kyannon/gba-ds/archive/2b7130a3b9499c699ca67a2714766ed409339a89')},
 'banana-gbads-mgba':{'banana-gbads-mgba-143adf5aa2a60c6036810b0cd72445e13d74b0e6.tar.gz':('32d73531d0fe743cfb27c0e11fb4869d495f6fd6a0162353fb73e29c26af64a7','https://github.com/mgba-emu/mgba/archive/143adf5aa2a60c6036810b0cd72445e13d74b0e6')},
 'banana-ppsspp-sa202':{'libretro-ppsspp202-facf1f401c5fe1cf56c66463352c80ec1f2f7419-git4.tar.gz':('0f260850714f46721c0fa12322622b56698c774e1db7ec0dc4a5ecbbe307e5a7','https://github.com/hrydgard/ppsspp.git')},
 'banana-duckstation-legacy':{'banana-duckstation-legacy-bfa792ddbff11c102521124f235ccb310cac6e6a.tar.gz':('c11858203f30038f616e6a5927686d9e00c8bbd369523609cabc89f57a8d7434','https://github.com/stenzek/duckstation/archive/bfa792ddbff11c102521124f235ccb310cac6e6a')},
 'banana-armsx2':{ARMSX2_ARCHIVE:(ARMSX2_SHA,ARMSX2_ORIGIN)},
 'duo-superdrastic-witness':{SUPERDRASTIC_ARCHIVE:(SUPERDRASTIC_SHA,SUPERDRASTIC_ORIGIN)},
 'banana-armsx2-shaderc':{
  'shaderc-2025.4.tar.gz':('8a89fb6612ace8954470aae004623374a8fc8b7a34a4277bee5527173b064faf','https://github.com/google/shaderc/archive/v2025.4'),
  'shaderc-glslang-7a47e2531cb334982b2a2dd8513dca0a3de4373d.tar.gz':('272d2725b140e09e85b96eecdc59c2e00c1a14cda2301767e1bf3c363a44b931','https://github.com/KhronosGroup/glslang/archive/7a47e2531cb334982b2a2dd8513dca0a3de4373d'),
  'shaderc-spirv-headers-b824a462d4256d720bebb40e78b9eb8f78bbb305.tar.gz':('c693867f10a7760ef1bcf85419d51783586768cc2c601d03841bc6a8b2554b9c','https://github.com/KhronosGroup/SPIRV-Headers/archive/b824a462d4256d720bebb40e78b9eb8f78bbb305'),
  'shaderc-spirv-tools-971a7b6e8d7740035bbff089bbbf9f42951ecfd5.tar.gz':('06b0a042f2e121e954badb4fd78c9e2d4bc7ed6087eceb26ab559c23cf94334f','https://github.com/KhronosGroup/SPIRV-Tools/archive/971a7b6e8d7740035bbff089bbbf9f42951ecfd5')},
 'banana-sdl3':{'SDL3-3.4.10.tar.gz':('12b34280415ec8418c864408b93d008a20a6530687ee613d60bfbd20411f2785','https://www.libsdl.org/release')},
 'banana-sdl3-ttf':{'SDL3_ttf-3.2.2.tar.gz':('63547d58d0185c833213885b635a2c0548201cc8f301e6587c0be1a67e1e045d','https://github.com/libsdl-org/SDL_ttf/releases/download/release-3.2.2')},
}
PROVIDERS={
 'bananads':{'libdrm.so.2','libasound.so.2'},'easyrpg':{'libSDL2-2.0.so.0'},
 'kyuhachi':{'libSDL2-2.0.so.0'},'gbads':{'libSDL2-2.0.so.0'},
 'duckstation-legacy':{'libSDL2-2.0.so.0'},
 'ppsspp-sa':{'libSDL3.so.0','libSDL3_ttf.so.0','libavcodec.so.60','libavformat.so.60','libavutil.so.58','libswscale.so.7','libzip.so.5','libEGL.so.1','libGLESv2.so.2'},
 'ppsspp-sa-vulkan':{'libSDL3.so.0','libSDL3_ttf.so.0','libavcodec.so.60','libavformat.so.60','libavutil.so.58','libswscale.so.7','libzip.so.5','libEGL.so.1','libGLESv2.so.2'},
 'armsx2':{'libSDL3.so.0','libcurl.so.4','libpcap.so.1'},
 'superdrastic':{'libdrm.so.2'},
}
FORBIDDEN_CONFIG={'BR2_PACKAGE_LIBRETRO_PPSSPP202','BR2_PACKAGE_FFMPEG_GPL','BR2_PACKAGE_FFMPEG_NONFREE',
 'BR2_PACKAGE_LINUX_FIRMWARE','BR2_PACKAGE_ROCKNIX_EXTRA_FIRMWARE','BR2_PACKAGE_QCOM_ADRENO_FIRMWARE',
 'BR2_PACKAGE_WIRELESS_REGDB','BR2_PACKAGE_HOST_GENIMAGE'}
# Required in both exact package lock and rights record, never inferred.
SUPERDRASTIC_COMPILE_ONLY = {
    'companion_compile_only':True,'proprietary_engine_included':False,
    'runtime_admitted':False,'target_install':False,'staging_install':False,
    'images_install':False,'constructor_execution':False,
}
PPSSPP_VULKAN_COMPILE_ONLY={
    'vulkan_compile_only':True,'runtime_admitted':False,'target_install':False,
    'staging_install':False,'images_install':False,'full_card_display_admitted':False,
    'direct_x11_wayland_admitted':False,
}
def superdrastic_compile_admission(engine,intent,meta):
    if engine=='ppsspp-sa-vulkan' and intent=='package-only':
        g.need(all(meta.get(k) is v for k,v in PPSSPP_VULKAN_COMPILE_ONLY.items()),
               'PPSSPP Vulkan compile-only admission missing')
    elif engine=='superdrastic' and intent=='package-only':
        g.need(all(meta.get(k) is v for k,v in SUPERDRASTIC_COMPILE_ONLY.items()),
               'SuperDraStic companion-only compile admission missing')
    elif engine in SOURCE_ONLY and intent=='package-only':
        g.need(False,engine+' has no compile admission')
def scope(engine,work):
    m=json.loads((work/'lock.json').read_text())
    g.need(m.get('engine')==engine and m.get('intent') in ('source-witness-only','legal-witness-only','package-only'),'wrong SA scope')
    superdrastic_compile_admission(engine,m['intent'],m)
    return m
def rights(engine,work,meta):
    p=g.safe_file(work/'source',RIGHTS[engine])
    g.need(g.file_digest(p)==meta['rights_sha256'],'SA rights bytes changed')
    r=json.loads(p.read_text())
    g.need(r.get('schema')=='duolite-public-rights-v1' and r.get('scope')==SCOPE and r.get('engine')==engine and
           r.get('source_review')=='reviewed' and r.get('omitted_payloads_review')=='reviewed' and r.get('source_notices'),
           'incomplete human source and rights review')
    superdrastic_compile_admission(engine,meta['intent'],r)
    for n in r['source_notices']:g.safe_file(work/'source',n)
    if engine=='armsx2':
        host=r['host_compiler_review'];p=g.safe_file(work/'source',host['source_lock_path'])
        g.need(host['status']=='reviewed' and host['source_lock_path']=='buildroot/package/banana-armsx2/llvm17-host-lock.json' and
               g.file_digest(p)==host['source_lock_sha256'] and g.file_digest(g.safe_file(work/'source','buildroot/package/banana-armsx2/llvm17-host-copyright.txt'))==host['notice_sha256'],
               'ARMSX2 exact host Clang rights witness changed')
    g.need(isinstance(r.get('packages'),dict) and len(r['packages'])==meta['package_count'],'incomplete SA rights matrix')
    return r
def stage(engine,intent,repo,commit,repo_name,work):
    repo=repo.resolve();work=work.resolve()
    g.need(repo_name==REPO and intent in ('source-witness-only','legal-witness-only','package-only'),'wrong public repo/intent')
    g.need(g.git(repo,'rev-parse','HEAD').decode().strip()==commit,'wrong checked-out commit')
    c=subprocess.run(['git','-C',str(repo),'config','--local','--name-only','--get-regexp',
                      r'^(http\..*\.extraheader|credential\..*|url\..*\.insteadof)$'],capture_output=True)
    g.need(c.returncode==1,'unsafe local credential config')
    allowed={g.WORKFLOW,WORKFLOW,g.QT_WORKFLOW,g.SM_KERNEL_WORKFLOW,g.SM_COMMON_WORKFLOW,g.SM_COMPILE_WORKFLOW,g.DC_SATURN_LEGAL_WORKFLOW,g.DC_SATURN_COMPILE_WORKFLOW};control={g.LOCK,*LOCKS.values(),*PLANS.values()}
    g.need(allowed==g.WORKFLOW_PATHS,'unexpected public workflow admission map')
    if intent=='package-only':
        try:m=json.loads(g.git(repo,'show',commit+':'+LOCKS[engine]))
        except subprocess.CalledProcessError:raise ValueError('reviewed per-engine SA package lock missing')
        g.need(m.get('schema')=='duolite-public-sa-lock-v1' and m.get('scope')==SCOPE and m.get('engine')==engine and
               m.get('repository')==REPO and m.get('buildroot_commit')==g.BUILDROOT and m.get('package_only') is True and
               m.get('rights_status')=='reviewed','wrong/incomplete SA package lock')
        for k in ('source_inventory_sha256','download_graph_sha256','rights_sha256','legal_warnings_sha256'):
            g.need(isinstance(m.get(k),str) and g.DIGEST.fullmatch(m[k]),'missing SA digest '+k)
        for k in ('source_entry_count','package_count','download_count'):
            g.need(type(m.get(k)) is int and m[k]>0,'missing SA count '+k)
    elif intent=='legal-witness-only':
        try:m=json.loads(g.git(repo,'show',commit+':'+PLANS[engine]))
        except subprocess.CalledProcessError:raise ValueError('reviewed per-engine SA source plan missing')
        g.need(m.get('schema')=='duolite-public-sa-source-plan-v1' and m.get('scope')=='public-source-sa-legal-witness-only' and m.get('engine')==engine and m.get('repository')==REPO and m.get('buildroot_commit')==g.BUILDROOT and m.get('legal_only') is True,'wrong SA source plan')
        for k in ('source_inventory_sha256','download_graph_sha256'):
            g.need(isinstance(m.get(k),str) and g.DIGEST.fullmatch(m[k]),'missing source-plan digest '+k)
        for k in ('source_entry_count','package_count','download_count'):
            g.need(type(m.get(k)) is int and m[k]>0,'missing source-plan count '+k)
    else:m={'intent':intent,'engine':engine,'repository':REPO,'commit':commit,'scope':'source-witness-only'}
    m['intent']=intent
    superdrastic_compile_admission(engine,intent,m)
    rows={}
    for row in g.git(repo,'ls-tree','-rz','--full-tree',commit).split(b'\0'):
        if not row:continue
        header,p=row.split(b'\t',1);mode,kind,oid=header.decode().split();name=p.decode()
        g.need(g.path_ok(name) and name not in rows and kind=='blob' and mode in ('100644','100755','120000'),'unexpected Git entry')
        g.need(not name.startswith('ota/') and name!='ota' and
               (not name.startswith('.github/workflows/') or name in allowed) and
               (not name.startswith(('tools/duolite/public-sa-locks/','tools/duolite/public-sa-source-plans/')) or name in control),'unexpected workflow/feed/control path')
        rows[name]=(mode,oid)
    g.need(WORKFLOW in rows,'SA workflow missing')
    src=work/'source';src.mkdir(mode=0o700)
    manifest=[];workflow_hashes={}
    proc=subprocess.Popen(['git','-C',str(repo),'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    try:
        for name,(mode,oid) in sorted(rows.items()):
            proc.stdin.write((oid+'\n').encode());proc.stdin.flush()
            got,kind,n=proc.stdout.readline().decode().split();g.need(got==oid and kind=='blob','bad Git blob')
            data=proc.stdout.read(int(n));g.need(proc.stdout.read(1)==b'\n','short blob')
            g.need(hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==oid,'wrong Git blob bytes')
            if name in control:continue
            if name in allowed:
                g.need(mode=='100644','unsafe workflow mode');workflow_hashes[name]=g.digest(data);continue
            manifest.append([name,mode,g.digest(data)])
            target=src/name;target.parent.mkdir(parents=True,exist_ok=True)
            g.need(not target.exists() and not target.is_symlink(),'duplicate materialized file')
            if mode=='120000':
                value=data.decode();g.need(g.link_ok(name,value),'unsafe source link');target.symlink_to(value)
            else:
                with target.open('xb') as f:f.write(data)
                target.chmod(int(mode,8)&0o777)
    finally:
        proc.stdin.close();proc.stdout.close();g.need(proc.wait()==0,'Git blob source read failed')
    g.need(workflow_hashes.get(g.QT_WORKFLOW)==g.QT_WORKFLOW_SHA,'unexpected reviewed Qt workflow bytes')
    g.need(workflow_hashes.get(g.SM_KERNEL_WORKFLOW)==g.SM_KERNEL_WORKFLOW_SHA,'unexpected reviewed SM7750 kernel workflow bytes')
    g.need(workflow_hashes.get(g.SM_COMMON_WORKFLOW)==g.SM_COMMON_WORKFLOW_SHA,'unexpected reviewed SM7750 common workflow bytes')
    g.need(workflow_hashes.get(g.SM_COMPILE_WORKFLOW)==g.SM_COMPILE_WORKFLOW_SHA,'unexpected reviewed SM7750 compile workflow bytes')
    g.need(workflow_hashes.get(g.DC_SATURN_LEGAL_WORKFLOW)==g.DC_SATURN_LEGAL_WORKFLOW_SHA,'unexpected reviewed DC/Saturn legal workflow bytes')
    g.need(workflow_hashes.get(g.DC_SATURN_COMPILE_WORKFLOW)==g.DC_SATURN_COMPILE_WORKFLOW_SHA,'unexpected reviewed DC/Saturn compile workflow bytes')
    count=len(manifest);h=g.digest(g.canon(manifest))
    if intent in ('package-only','legal-witness-only'):
        g.need(count==m['source_entry_count'] and h==m['source_inventory_sha256'] and
               workflow_hashes==m.get('workflow_sha256s'),'reviewed SA source/workflow inventory changed')
        if intent=='package-only':rights(engine,work,m)
    else:m.update(source_entry_count=count,source_inventory_sha256=h,workflow_sha256s=workflow_hashes)
    (work/'source-inventory.json').write_bytes(g.canon(manifest));(work/'lock.json').write_bytes(g.canon(m))
    print('Exact public source witness identity',engine,count,h,'intent',intent)
def profile(work):
    s=importlib.util.spec_from_file_location('public_profile',work/'source/tools/duolite/prepare-public-owner-clean-config.py')
    p=importlib.util.module_from_spec(s);s.loader.exec_module(p);return p
def overrides(engine):
    return {**B[engine][1],'BR2_JLEVEL':'2','BR2_DOWNLOAD_FORCE_CHECK_HASHES':'y'}
def override(text,values):
    return '\n'.join([x for x in text.splitlines() if not any(x.startswith(k+'=') or x=='# '+k+' is not set' for k in values)]
                     +[k+'='+v for k,v in values.items()])+'\n'
def configure(engine,work):
    scope(engine,work);g.verify_materialized(work)
    p=profile(work);cfg=work/'out/.config';p.verify(work/'source',cfg)
    prev=cfg.read_text();g.need(all(k+'=y' not in prev.splitlines() for _,opts in B.values() for k in opts),'base SA unexpectedly enabled')
    (work/'baseline-config').write_text(prev);cfg.write_text(override(prev,overrides(engine)))
def config_check(engine,work):
    scope(engine,work);g.verify_materialized(work)
    p=profile(work);src=work/'source';cfg=(work/'out/.config').read_text()
    p.owner_generator(src).verify(cfg,override(p.audit_export(src),overrides(engine)))
    lines=set(cfg.splitlines());opts=overrides(engine)
    g.need(all(k+'='+v in lines for k,v in opts.items()),'SA configuration flags dropped')
    g.need(not any(k+'=y' in lines for k in FORBIDDEN_CONFIG),'forbidden firmware/libretro/codec config')
    if engine=='superdrastic':
        g.need(not any(k+'=y' in lines for k in ('BR2_PACKAGE_SUPERDRASTIC','BR2_PACKAGE_DRASTIC')),
               'proprietary DraStic runtime is not admitted')
    # Exactly one shared base selector belongs to the two PPSSPP lanes.
    # Vulkan itself stays denied in the existing GLES lane and all other SA.
    shared={'BR2_PACKAGE_BANANA_PPSSPP_SA202'} if engine in ('ppsspp-sa','ppsspp-sa-vulkan') else set()
    g.need(not any(k+'=y' in lines for lane,(_,choices) in B.items() if lane!=engine for k in choices if k not in shared),'another SA selected')
    g.need(p.configured_cores(cfg)==p.configured_cores((work/'baseline-config').read_text()),'portable core profile changed')
    print('PASS resolved strict scoped SA configuration',engine)
def raw_graph(engine,work):
    config_check(engine,work)
    g.need(g.git(work/'buildroot','rev-parse','HEAD').decode().strip()==g.BUILDROOT,'wrong Buildroot identity')
    a=json.loads((work/'show-info.json').read_text())
    return a
def uri(u):
    # Buildroot 2026.02.3 emits wget+https for explicit SITE_METHOD=wget;
    # normalize that specific transport, retaining all public URI checks.
    normalized=u.split('+',1)[1] if u.startswith(('git+','http+','https+','wget+')) else u
    g.origin(normalized)
    return normalized.rstrip('/')
def archive_uri(engine,k,name,u,work):
    if engine=='armsx2' and k=='banana-armsx2' and name==ARMSX2_ARCHIVE:
        expected='file+file://'+str(work/'armsx2-source-cache')
        g.need(u==expected,'unreviewed ARMSX2 filtered archive transport')
        return ARMSX2_ORIGIN
    if engine=='superdrastic' and k=='duo-superdrastic-witness' and name==SUPERDRASTIC_ARCHIVE:
        src=work/'source';directory=src/SUPERDRASTIC_DIRECTORY
        allowed={'file+'+directory.as_posix(),'file+'+(src/'buildroot').as_posix()+'/../'+SUPERDRASTIC_DIRECTORY}
        g.need(u in allowed,'unreviewed SuperDraStic curated archive transport')
        p=g.safe_file(src,SUPERDRASTIC_DIRECTORY+'/'+name)
        g.need(p.stat().st_size==768285 and g.file_digest(p)==SUPERDRASTIC_SHA,'reviewed SuperDraStic source archive differs')
        return SUPERDRASTIC_ORIGIN
    return uri(u)
def closure_uris(engine,k,name,urls,work):
    checked=[archive_uri(engine,k,name,u,work) for u in urls]
    if engine=='armsx2' and k=='banana-armsx2':
        g.need(name==ARMSX2_ARCHIVE and checked==[ARMSX2_ORIGIN],'unexpected ARMSX2 sources')
        return checked
    if engine=='superdrastic' and k=='duo-superdrastic-witness':
        g.need(name==SUPERDRASTIC_ARCHIVE and checked==[SUPERDRASTIC_ORIGIN],'unexpected SuperDraStic sources')
        return checked
    # Preserve the exact existing graph representation for all other sources.
    return urls
def witness_graph(engine,work):
    a=raw_graph(engine,work);result=[]
    for k in PKGS[engine]:
        v=a[k];pins=PINS[k];d=v['downloads'];sources={x['source'] for x in d}
        g.need(sources==set(pins) and len(d)==len(sources),'source package archive set changed '+k)
        sub=v['dl_dir'];g.need(g.TOKEN.fullmatch(sub) and sub not in ('.','..'),'bad download directory')
        for x in d:
            name=x['source'];h,u=pins[name]
            g.need(len(x['uris'])==1 and archive_uri(engine,k,name,x['uris'][0],work)==u,'source URI changed '+name)
            g.need(g.hash_declarations(v,name,work/'buildroot',work/'source')==h,'source SHA declaration changed '+name)
        licenses={}
        for hpath in v['hashes']:
            p=Path(hpath);p=(work/'buildroot'/p if not p.is_absolute() else p).resolve(strict=True)
            g.need(p.is_relative_to(work/'buildroot') or p.is_relative_to(work/'source'),'hash file outside source')
            for line in p.read_text().splitlines():
                m=re.match(r'^sha256\s+([0-9a-f]{64})\s+(\S+)\s*$',line)
                if m and m[2] not in sources:
                    g.need(g.path_ok(m[2]) and licenses.get(m[2],m[1])==m[1],'unqualified notice path or digest')
                    licenses[m[2]]=m[1]
        g.need(licenses and set(v['license_files'])<=set(licenses),'missing exact license SHA '+k)
        if k=='banana-armsx2-shaderc':
            g.need(set(SHADERC_NOTICE_SPLIT)==sources and
                   {a+b for a,b in SHADERC_NOTICE_SPLIT.values()}==set(licenses)==set(v['license_files']),
                   'shaderc split notice map not exact')
        if k=='banana-armsx2':
            g.need(len(licenses)==34 and set(licenses)==set(v['license_files']) and
                   v['install_target'] is False and v['install_staging'] is False,'unexpected ARMSX2 notice/install scope')
        if k=='duo-superdrastic-witness':
            g.need(len(licenses)==6 and set(licenses)==set(v['license_files']) and
                   v['install_target'] is False and v['install_staging'] is False and v['install_images'] is False,
                   'unexpected SuperDraStic source/notice/install scope')
        result.append({'package':k,'subdir':sub,'sources':pins,'licenses':licenses})
    (work/'witness-graph.json').write_bytes(g.canon(result))
    print('PASS exact source-witness package graph',engine,len(result))
def tar_notices(archive,wanted,raw_dot_root=False):
    seen=set();raw_seen=set()
    with tarfile.open(archive,'r|*') as t:
        for m in t:
            if raw_dot_root:
                # Exact Kyuhachi corresponding-source tar uses a literal './'
                # root. GNU tar --strip-components=1 consumes it; PurePosixPath
                # would erase it too early and strip the actual source folder.
                if m.name in ('.','./'):
                    g.need(m.isdir() and '.' not in raw_seen,'unsafe duplicate tar root')
                    raw_seen.add('.');continue
                g.need(m.name.startswith('./'),'unexpected corresponding-source tar root')
                rel=m.name[2:].rstrip('/') if m.isdir() else m.name[2:]
                g.need(rel and not rel.startswith('/') and chr(92) not in rel and
                       not any(ord(c)<32 or ord(c)==127 for c in rel) and
                       not any(x in ('','.','..') for x in rel.split('/')) and
                       rel not in raw_seen and (m.isfile() or m.isdir()),
                       'unsafe corresponding-source tar member '+rel)
                raw_seen.add(rel)
            else:
                parts=PurePosixPath(m.name).parts
                if len(parts)<2:continue
                rel='/'.join(parts[1:])
            if rel not in wanted:continue
            g.need(m.isfile() and rel not in seen and m.size<2*1024*1024,'unsafe license tar entry')
            with t.extractfile(m) as h:g.need(hashlib.file_digest(h,'sha256').hexdigest()==wanted[rel],'license bytes changed '+rel)
            seen.add(rel)
    g.need(seen==set(wanted),'pinned license missing from archive: '+str(sorted(set(wanted)-seen)))
def armsx2_cache_check(engine,work):
    m=scope(engine,work)
    g.need(engine=='armsx2' and m['intent'] in ('source-witness-only','legal-witness-only','package-only'),
           'not ARMSX2 source lane')
    if m['intent']=='package-only':
        g.need(m.get('rights_status')=='reviewed' and m.get('package_only') is True,
               'ARMSX2 package cache has no reviewed compile lock')
        r=rights(engine,work,m)
        g.need(r.get('download_graph_sha256')==m['download_graph_sha256'] and
               r['public_legal_witness']['graph_sha256']==m['download_graph_sha256'],
               'ARMSX2 package cache rights/graph differ')
    cache=work/'armsx2-source-cache'
    g.need(cache.is_dir() and not cache.is_symlink() and cache.resolve(strict=True)==cache and
           {p.name for p in cache.iterdir()}=={ARMSX2_ARCHIVE},'unexpected ARMSX2 source cache')
    p=g.safe_file(cache,ARMSX2_ARCHIVE)
    g.need(p.stat().st_size==70041600 and g.file_digest(p)==ARMSX2_SHA,'ARMSX2 generated source cache differs')
    print('PASS exact generated ARMSX2 source cache')
def superdrastic_archive_check(path,work):
    import tempfile
    g.need(path.stat().st_size==768285 and g.file_digest(path)==SUPERDRASTIC_SHA,'unexpected SuperDraStic source bytes')
    prefix='superdrastic-38ddea84-source-only/'
    with tempfile.TemporaryDirectory(prefix='superdrastic-source-',dir=work) as d:
        root=Path(d);seen=set()
        with tarfile.open(path,'r:gz') as tar:
            for entry in tar:
                rel=entry.name[len(prefix):]
                g.need(entry.name.startswith(prefix) and g.path_ok(rel) and entry.isfile() and
                       rel not in seen and entry.size<4*1024*1024,'unsafe SuperDraStic source member')
                target=root/rel;target.parent.mkdir(parents=True,exist_ok=True)
                with tar.extractfile(entry) as f, target.open('xb') as out:
                    out.write(f.read())
                seen.add(rel)
        g.need(len(seen)==122 and 'SOURCE-MANIFEST.json' in seen,'unexpected SuperDraStic source set')
        subprocess.run([sys.executable,'-B',str(g.safe_file(work/'source','buildroot/package/duo-superdrastic-witness/verify-source.py')),str(root)],check=True)
    print('PASS exact source-only SuperDraStic companion; no proprietary engine, media or shader assets')
def witness_downloads(engine,work):
    scope(engine,work);g.verify_materialized(work)
    if engine=='armsx2':armsx2_cache_check(engine,work)
    for row in json.loads((work/'witness-graph.json').read_text()):
        for name,(h,_url) in row['sources'].items():
            path=g.safe_file(work/'dl',row['subdir']+'/'+name)
            g.need(g.file_digest(path)==h,'actual source SHA mismatch '+name)
            licenses=row['licenses']
            if row['package']=='bananads':
                if name.startswith('906e9e'):
                    licenses={'LICENSE':licenses['melonds/LICENSE']}
                else:licenses={p:h for p,h in licenses.items() if not p.startswith('melonds/')}
            if row['package']=='banana-armsx2-shaderc':
                shard=SHADERC_NOTICE_SPLIT[name]
                licenses={shard[1]:licenses[shard[0]+shard[1]]}
            if row['package']=='banana-armsx2':
                g.need(path.stat().st_size==70041600,'unexpected filtered archive length')
            if row['package']=='duo-superdrastic-witness':
                superdrastic_archive_check(path,work)
            tar_notices(path,licenses,raw_dot_root=row['package']=='banana-kyuhachi')
            print(json.dumps({'engine':engine,'source':name,'sha256':h,'bytes':path.stat().st_size,
                              'license_sha256s':licenses,'scope':'public source and notice witness only'},sort_keys=True))
    if engine in ('ppsspp-sa','ppsspp-sa-vulkan'):
        ev=work/'upstream-source-proof';ev.mkdir(exist_ok=True)
        v=work/'dl/libretro-ppsspp202'
        (ev/'sources-vars.txt').write_text('LIBRETRO_PPSSPP202_DL_DIR='+str(v)+'\nLIBRETRO_PPSSPP202_SOURCE=libretro-ppsspp202-facf1f401c5fe1cf56c66463352c80ec1f2f7419-git4.tar.gz\n')
        subprocess.run([sys.executable,'-B',str(work/'source/buildroot/board/duolite/verify-ppsspp202-package.py'),'source',str(ev),str(work/'out')],check=True)
        print('PASS exact official recursive PPSSPP source/tree and gitlinks (no RetroArch build)')
def resolved_closure(engine,work,a):
    # Buildroot's host-tool choices may differ between hosts. Report names from
    # BOTH actual dependency queries, never turn that drift into permission.
    pkg=B[engine][0];tokens=(work/'closure.txt').read_text().split()
    valid=lambda k: isinstance(k,str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_+.-]*',k)
    bad=sum(1 for k in tokens if not valid(k))
    closure={pkg,*(k for k in tokens if valid(k))}
    reached=set();missing=set();todo=[pkg]
    while todo:
        k=todo.pop()
        g.need(valid(k),'invalid graph package name')
        if k in reached or k in missing:continue
        if k not in a:missing.add(k);continue
        reached.add(k);todo+=a[k].get('dependencies',[])
    print(json.dumps({'engine':engine,'scope':'actual-public-dependency-closure-only',
                      'packages':sorted(reached),'make_only':sorted(closure-reached),
                      'graph_only':sorted(reached-closure),'missing_graph':sorted(missing),
                      'invalid_make_tokens':bad},sort_keys=True),flush=True)
    g.need(not bad and not missing and closure==reached,
           'recursive package graph differs: inspect exact closure diagnostic')
    return reached
def closure_witness(engine,work):
    m=scope(engine,work);g.need(m['intent']=='source-witness-only','not source witness lane')
    a=raw_graph(engine,work);closure=resolved_closure(engine,work,a)
    plan={}
    for k in sorted(closure):
        if engine in SOURCE_FIRST:
            g.need(not re.fullmatch(r'(linux|linux-firmware.*|qcom-adreno-firmware|rocknix-extra-firmware|wireless-regdb|host-genimage|rootfs-.*|banana-ui|retroarch|libretro-.*|bananafront|drastic|superdrastic)',k) and
                   not (k in {v[0] for v in B.values()} and k!=B[engine][0]),'unexpected source-only SA closure '+k)
        v=a[k];d=[]
        for x in v.get('downloads',[]):
            name=x['source'];sub=v['dl_dir'];g.need(g.TOKEN.fullmatch(name) and g.TOKEN.fullmatch(sub) and name not in ('.','..') and sub not in ('.','..'),'bad archive path')
            urls=closure_uris(engine,k,name,x['uris'],work)
            h=g.hash_declarations(v,name,work/'buildroot',work/'source')
            d.append({'source':name,'uris':urls,'sha256':h})
        plan[k]={'version':v.get('version'),'licenses':v.get('licenses'),'license_files':v.get('license_files',[]),
                 'redistributable':v.get('redistributable'),'dl_dir':v.get('dl_dir'),'dependencies':sorted(v.get('dependencies',[])),'downloads':d}
        print(json.dumps({'scope':'public-dependency-source-metadata-only','package':k,'evidence':plan[k]},sort_keys=True))
    print('Actual public dependency metadata digest',engine,len(plan),g.digest(g.canon(plan)))
def graph(engine,work):
    m=scope(engine,work);g.need(m['intent'] in ('package-only','legal-witness-only'),'no reviewed source plan')
    a=raw_graph(engine,work)
    r=rights(engine,work,m) if m['intent']=='package-only' else None
    pkg=B[engine][0];closure=resolved_closure(engine,work,a)
    if r is not None:
        unreviewed=sorted(closure-set(r['packages']));stale=sorted(set(r['packages'])-closure)
        g.need(not unreviewed and not stale,'unresolved rights closure: unreviewed='+str(unreviewed)+' stale='+str(stale))
    plan={};downloads={}
    for k in sorted(closure):
        g.need(not re.fullmatch(r'(linux|linux-firmware.*|qcom-adreno-firmware|rocknix-extra-firmware|wireless-regdb|host-genimage|rootfs-.*|banana-ui|retroarch|libretro-.*|bananafront|drastic|superdrastic)',k),'unsafe unrelated package '+k)
        g.need(not (k in {v[0] for v in B.values()} and k!=pkg),'unrelated SA package')
        if r is not None:
            q=r['packages'][k]
            g.need(q.get('status')=='reviewed' and isinstance(q.get('basis'),str) and q['basis'].strip() and
                   isinstance(q.get('obligations'),str) and q['obligations'].strip(),'missing package rights '+k)
        v=a[k];d=[]
        for x in v.get('downloads',[]):
            name=x['source'];sub=v['dl_dir'];g.need(g.TOKEN.fullmatch(name) and g.TOKEN.fullmatch(sub) and name not in ('.','..') and sub not in ('.','..'),'bad archive path')
            urls=closure_uris(engine,k,name,x['uris'],work)
            h=g.hash_declarations(v,name,work/'buildroot',work/'source')
            key=sub+'/'+name;g.need(key not in downloads or downloads[key]==h,'conflicting archive')
            downloads[key]=h;d.append({'source':name,'uris':urls,'sha256':h})
        plan[k]={'version':v.get('version'),'licenses':v.get('licenses'),'license_files':v.get('license_files',[]),
                 'redistributable':v.get('redistributable'),'dl_dir':v.get('dl_dir'),'dependencies':sorted(v.get('dependencies',[])),'downloads':d}
    g.need(len(plan)==m['package_count'] and len(downloads)==m['download_count'] and
           g.digest(g.canon(plan))==m['download_graph_sha256'],'SA closure changed: review before compile')
    (work/'verified-downloads.json').write_bytes(g.canon(downloads))
    (work/'verified-package-graph.json').write_bytes(g.canon(plan))
    print('PASS exact complete SA source graph'+(' and rights matrix' if r is not None else ' only; no rights review'),engine,len(plan),len(downloads))
# The only historical HTTP archives in the reviewed source-only legal graphs.
# Qt's hosted archive witness proved the first three exact HTTPS bytes. Google's
# own WebP download page links the fourth direct storage URL; independently
# fetched archive and COPYING match the declared Buildroot hashes. No recipe
# URI changes, mirror fallback, or redistribution permission.
SOURCE_ONLY_HTTPS = {
 'libyaml/yaml-0.2.5.tar.gz':('http+http://pyyaml.org/download/libyaml','https://pyyaml.org/download/libyaml/yaml-0.2.5.tar.gz',609454,'c642ae9b75fee120b2d96c712538bd2cf283228d2337df2cf2988e3c02678ef4'),
 'libpthread-stubs/libpthread-stubs-0.5.tar.xz':('http+http://xcb.freedesktop.org/dist','https://xcb.freedesktop.org/dist/libpthread-stubs-0.5.tar.xz',56980,'59da566decceba7c2a7970a4a03b48d9905f1262ff94410a649224e33d2442bc'),
 'xlib_libxshmfence/libxshmfence-1.3.3.tar.xz':('http+http://xorg.freedesktop.org/releases/individual/lib','https://xorg.freedesktop.org/releases/individual/lib/libxshmfence-1.3.3.tar.xz',264860,'d4a4df096aba96fea02c029ee3a44e11a47eb7f7213c1a729be83e85ec3fde10'),
 'webp/libwebp-1.6.0.tar.gz':('http+http://downloads.webmproject.org/releases/webp','https://storage.googleapis.com/downloads.webmproject.org/releases/webp/libwebp-1.6.0.tar.gz',4296070,'e4ab7009bf0629fd11982d4c2aa83964cf244cffba7347ecd39019a9e38c4564'),
}
# Canonical GNU hosts for the exact SuperDrastic legal closure. The hosted
# autoconf ftpmirror redirect failed TLS hostname verification. All six
# canonical URLs returned direct HTTPS 200 with declared SHA and bytes;
# no change to the package graph or ARMSX2 transport admission.
SUPERDRASTIC_GNU_HTTPS = {
 'autoconf/autoconf-2.72.tar.xz':('https+https://ftpmirror.gnu.org/autoconf','https://ftp.gnu.org/gnu/autoconf/autoconf-2.72.tar.xz',1389680,'ba885c1319578d6c94d46e9b0dceb4014caafe2490e437a0dbca3f270a223f5a'),
 'autoconf-archive/autoconf-archive-2023.02.20.tar.xz':('https+https://ftpmirror.gnu.org/autoconf-archive','https://ftp.gnu.org/gnu/autoconf-archive/autoconf-archive-2023.02.20.tar.xz',678184,'71d4048479ae28f1f5794619c3d72df9c01df49b1c628ef85fde37596dc31a33'),
 'automake/automake-1.16.5.tar.xz':('https+https://ftpmirror.gnu.org/automake','https://ftp.gnu.org/gnu/automake/automake-1.16.5.tar.xz',1601740,'f01d58cd6d9d77fbdca9eb4bbd5ead1988228fdb73d6f7a201f5f8d6b118b469'),
 'gperf/gperf-3.3.tar.gz':('https+https://ftpmirror.gnu.org/gperf','https://ftp.gnu.org/gnu/gperf/gperf-3.3.tar.gz',1831294,'fd87e0aba7e43ae054837afd6cd4db03a3f2693deb3619085e6ed9d8d9604ad8'),
 'libtool/libtool-2.4.6.tar.xz':('https+https://ftpmirror.gnu.org/libtool','https://ftp.gnu.org/gnu/libtool/libtool-2.4.6.tar.xz',973080,'7c87a8c2c8c0fc9cd5019e402bed4292462d00a718a7cd5f11218153bf28b26f'),
 'm4/m4-1.4.21.tar.xz':('https+https://ftpmirror.gnu.org/m4','https://ftp.gnu.org/gnu/m4/m4-1.4.21.tar.xz',2080016,'f25c6ab51548a73a75558742fb031e0625d6485fe5f9155949d6486a2408ab66'),
}
# Xiph's declared HTTP routes redirected to these exact HTTPS publisher-selected
# OSL endpoints in the prior actual public GL legal run; direct 200, size,
# archive and declared license hashes were separately observed before admission.
PPSSPP_VULKAN_XIPH_HTTPS={
 'libogg/libogg-1.3.6.tar.xz':('http+http://downloads.xiph.org/releases/ogg','https://ftp.osuosl.org/pub/xiph/releases/ogg/libogg-1.3.6.tar.xz',439952,'5c8253428e181840cd20d41f3ca16557a9cc04bad4a3d04cce84808677fa1061'),
 'libtheora/libtheora-1.2.0.tar.xz':('http+http://downloads.xiph.org/releases/theora','https://ftp.osuosl.org/pub/xiph/releases/theora/libtheora-1.2.0.tar.xz',1803124,'ebdf77a8f5c0a8f7a9e42323844fa09502b34eb1d1fece7b5f54da41fe2122ec'),
}
def source_only_https_plan(engine,work):
    m=scope(engine,work)
    g.need(engine in SOURCE_FIRST and (m['intent']=='legal-witness-only' or
           (engine in ('armsx2','superdrastic','ppsspp-sa-vulkan') and m['intent']=='package-only')),'not reviewed source-first transport')
    graph=json.loads(g.safe_file(work,'verified-package-graph.json').read_text())
    d=json.loads(g.safe_file(work,'verified-downloads.json').read_text())
    g.need(len(graph)==m['package_count'] and len(d)==m['download_count'] and
           g.digest(g.canon(graph))==m['download_graph_sha256'],'source-only transport graph differs from reviewed plan')
    keys=set(SOURCE_ONLY_HTTPS) if engine=='armsx2' else {'libpthread-stubs/libpthread-stubs-0.5.tar.xz'}
    if engine=='ppsspp-sa-vulkan':keys={'libpthread-stubs/libpthread-stubs-0.5.tar.xz','libyaml/yaml-0.2.5.tar.gz','xlib_libxshmfence/libxshmfence-1.3.3.tar.xz'}
    http_expected={k:SOURCE_ONLY_HTTPS[k] for k in keys}
    if engine=='ppsspp-sa-vulkan':http_expected.update(PPSSPP_VULKAN_XIPH_HTTPS)
    gnu_expected=SUPERDRASTIC_GNU_HTTPS if engine=='superdrastic' else {}
    expected={**http_expected,**gnu_expected}
    http_seen={};gnu_seen={}
    for v in graph.values():
        for x in v['downloads']:
            key=v['dl_dir']+'/'+x['source']
            if any(u.startswith(('http+http://','http://')) for u in x['uris']):
                g.need(len(x['uris'])==1 and key in http_expected,'unreviewed historical HTTP source '+key)
                row=(x['uris'][0],x['sha256'])
                g.need(key not in http_seen or http_seen[key]==row,'conflicting historical HTTP source '+key)
                http_seen[key]=row
            if key in gnu_expected:
                g.need(len(x['uris'])==1,'unexpected canonical GNU source URI set '+key)
                row=(x['uris'][0],x['sha256'])
                g.need(key not in gnu_seen or gnu_seen[key]==row,'conflicting canonical GNU source '+key)
                gnu_seen[key]=row
    g.need(http_seen=={k:(v[0],v[3]) for k,v in http_expected.items()} and
           gnu_seen=={k:(v[0],v[3]) for k,v in gnu_expected.items()} and
           all(d.get(k)==v[3] for k,v in expected.items()),'source set differs from reviewed HTTPS transport')
    return expected,m['download_graph_sha256']
def source_only_https_seed(engine,work):
    g.verify_materialized(work)
    expected,digest=source_only_https_plan(engine,work)
    dl=work/'dl'
    g.need(dl.is_dir() and dl.resolve(strict=True)==dl and not dl.is_symlink() and not any(dl.iterdir()),'HTTPS transport must start with cold exact download directory')
    audit=work/'source-https-transport.json'
    g.need(not os.path.lexists(audit),'stale HTTPS transport receipt')
    rows=[]
    for key,(declared,url,size,sha) in sorted(expected.items()):
        g.need(g.path_ok(key) and key.count('/')==1,'unsafe HTTPS archive path')
        p=dl/key;p.parent.mkdir(mode=0o700);part=p.parent/'.verified-https.part'
        g.need(not os.path.lexists(p) and not os.path.lexists(part),'unexpected HTTPS destination')
        # All admitted canonical endpoints were independently observed direct HTTP 200 over HTTPS.
        # Do not follow redirects at all, even to another official host.
        raw=subprocess.run(['curl','--fail','--silent','--show-error','--proto','=https','--proto-redir','=https',
            '--connect-timeout','10','--max-time','120','--max-filesize',str(size),'--retry','2',
            '--output',str(part),'--write-out','%{http_code}\n%{url_effective}\n%{size_download}\n%{redirect_url}\n',url],
            check=True,text=True,stdout=subprocess.PIPE,timeout=380).stdout
        g.need(raw==f'200\n{url}\n{size}\n\n','HTTPS source endpoint/size/status changed '+key)
        f=g.safe_file(p.parent,part.name)
        g.need(f.stat().st_size==size and g.file_digest(f)==sha,'HTTPS source archive bytes changed '+key)
        os.link(f,p);f.unlink()
        rows.append({'key':key,'declared_uri':declared,'https_url':url,'effective_url':url,'sha256':sha,'bytes':size,'http_status':200})
        print('SA_SOURCE_HTTPS_TRANSPORT '+g.canon(rows[-1]).decode())
    with audit.open('xb') as f:f.write(g.canon({'scope':'official HTTPS transport only; source-only legal observation','engine':engine,'graph_sha256':digest,'transports':rows}))
def source_only_https_verify(engine,work):
    expected,digest=source_only_https_plan(engine,work)
    audit=json.loads(g.safe_file(work,'source-https-transport.json').read_text())
    rows=[{'key':key,'declared_uri':declared,'https_url':url,'effective_url':url,'sha256':sha,'bytes':size,'http_status':200}
          for key,(declared,url,size,sha) in sorted(expected.items())]
    g.need(audit=={'scope':'official HTTPS transport only; source-only legal observation','engine':engine,'graph_sha256':digest,'transports':rows},'source HTTPS transport audit differs from exact approved archive set')
    for row in rows:
        p=g.safe_file(work/'dl',row['key'])
        g.need(p.stat().st_size==row['bytes'] and g.file_digest(p)==row['sha256'],'transported source bytes changed '+row['key'])
def downloads(engine,work):
    g.need(scope(engine,work)['intent'] in ('package-only','legal-witness-only'),'not a reviewed source lane');g.downloads(work)
    if engine in SOURCE_FIRST:source_only_https_verify(engine,work)
def legal(engine,work):
    m=scope(engine,work);g.need(m['intent']=='package-only','no package review')
    for name in ('manifest.csv','host-manifest.csv'):
        g.need(g.safe_file(work,'out/legal-info/'+name).stat().st_size>0,'missing license manifest')
    p=work/'out/legal-info/.warnings'
    warning=p.read_text() if p.exists() else ''
    log=g.safe_file(work,'legal-info.log').read_text()
    # Buildroot may exit successfully even after reporting a missing
    # license hash or another legal-info ERROR. Never treat it as a pass.
    errors=sum(x.strip().startswith('ERROR:') for v in (warning,log) for x in v.splitlines())
    g.need(not errors,'legal-info recorded '+str(errors)+' errors; review before compilation')
    rows={k:sorted(x.strip() for x in v.splitlines() if x.strip().startswith('WARNING:')) for k,v in (('package_warnings',warning),('log',log))}
    g.need(g.digest(g.canon(rows))==m['legal_warnings_sha256'],'unreviewed legal warning set')
    if engine in ('armsx2','superdrastic','ppsspp-sa-vulkan'):
        evidence=rights(engine,work,m)['public_legal_witness']
        g.need(evidence['graph_sha256']==m['download_graph_sha256'] and evidence['warnings_sha256']==m['legal_warnings_sha256'],
               'source-first SA actual legal witness identity differs')
        out=work/'out/legal-info';notices=[];manifests={}
        for name in ('manifest.csv','host-manifest.csv'):
            p=g.safe_file(out,name)
            with p.open(newline='',encoding='utf-8') as f:rows_csv=list(csv.reader(f))
            g.need(rows_csv and rows_csv[0][0].strip().upper()=='PACKAGE','missing source-first SA legal manifest header')
            manifests[name]={'rows':len(rows_csv)-1,'sha256':g.file_digest(p)}
        for directory in ('licenses','host-licenses'):
            for p in sorted((out/directory).rglob('*')):
                g.need(not p.is_symlink(),'unsafe source-first SA legal notice')
                if p.is_file():
                    rel=p.relative_to(out).as_posix();q=g.safe_file(out,rel)
                    notices.append({'path':rel,'sha256':g.file_digest(q),'bytes':q.stat().st_size})
        g.need(manifests==evidence['manifests'] and len(notices)==evidence['notices_count'] and
               g.digest(g.canon(notices))==evidence['notices_sha256'],'source-first SA actual legal manifests/notices changed')
        print('PASS exact '+engine+' legal notice and manifest receipt',len(notices),evidence['notices_sha256'])
    print('PASS exact reviewed package legal warnings',engine,len(rows['package_warnings']),len(rows['log']))
def legal_witness(engine,work,rc):
    m=scope(engine,work);g.need(m['intent']=='legal-witness-only','not legal witness lane')
    downloads(engine,work);config_check(engine,work)
    plan=json.loads(g.safe_file(work,'verified-package-graph.json').read_text())
    g.need(len(plan)==m['package_count'] and g.digest(g.canon(plan))==m['download_graph_sha256'],'source plan changed')
    out=work/'out/legal-info';p=out/'.warnings'
    warning=g.safe_file(out,'.warnings').read_text() if p.exists() else ''
    log=g.safe_file(work,'legal-info.log').read_text(errors='replace')
    traces={'package_warnings':warning,'log':log}
    errors={k:sorted(x.strip().replace(str(work),'<work>') for x in v.splitlines() if x.strip().startswith('ERROR:')) for k,v in traces.items()}
    warnings={k:sorted(x.strip() for x in v.splitlines() if x.strip().startswith('WARNING:')) for k,v in traces.items()}
    for k,items in errors.items():
        for x in items:print('SA_LEGAL_ERROR '+g.canon({'where':k,'text':x}).decode())
    for k,items in warnings.items():
        for x in items:print('SA_LEGAL_WARNING '+g.canon({'where':k,'text':x}).decode())
    manifests={};notices=[]
    for name in ('manifest.csv','host-manifest.csv'):
        p=out/name
        if p.is_file() and not p.is_symlink():
            with p.open(newline='',encoding='utf-8') as f:rows=list(csv.reader(f))
            g.need(rows and rows[0][0].strip().upper()=='PACKAGE','missing legal-info header')
            manifests[name]={'sha256':g.file_digest(p),'rows':len(rows)-1}
            for row in rows[1:]:print('SA_LEGAL_MANIFEST '+g.canon({'manifest':name,'row':row}).decode())
    for directory in ('licenses','host-licenses'):
        base=out/directory
        if base.is_dir() and not base.is_symlink():
            for p in sorted(base.rglob('*')):
                g.need(not p.is_symlink(),'unsafe notice symlink')
                if p.is_file():
                    path=p.relative_to(out).as_posix()
                    row={'path':path,'sha256':g.file_digest(g.safe_file(out,path)),'bytes':p.stat().st_size}
                    notices.append(row);print('SA_LEGAL_NOTICE '+g.canon(row).decode())
    result={'scope':'source-only legal observation; no rights or build approval','engine':engine,'graph_sha256':m['download_graph_sha256'],'exit_code':int(rc),'errors':errors,'warnings':warnings,'warnings_sha256':g.digest(g.canon(warnings)),'manifests':manifests,'notices_count':len(notices),'notices_sha256':g.digest(g.canon(notices))}
    print('SA_LEGAL_RESULT '+g.canon(result).decode())
    g.need(int(rc)==0 and len(manifests)==2 and all(x['rows']>0 for x in manifests.values()) and notices and not any(errors.values()),'incomplete legal witness or unresolved ERROR; no rights approval')
    images=work/'out/images'
    g.need(not images.exists() or not any(images.iterdir()),'unexpected image')
def ppsspp_sdk_metadata(work,engine='ppsspp-sa'):
    g.need(engine in PPSSPP_ENGINES|{'armsx2','superdrastic'} and scope(engine,work)['intent']=='package-only','no SA package review')
    host=work/'out/host';triple='aarch64-buildroot-linux-gnu';stage=host/triple/'sysroot'
    expected={'GNU_TARGET_NAME':triple,'HOST_DIR':str(host),'STAGING_DIR':str(stage),
              'TARGET_CROSS':str(host/'bin/aarch64-linux-')}
    actual={}
    receipt={'ppsspp-sa':'ppsspp-sdk-vars.txt','ppsspp-sa-vulkan':'ppsspp-sdk-vars.txt','armsx2':'armsx2-sdk-vars.txt','superdrastic':'superdrastic-sdk-vars.txt'}[engine]
    for line in g.safe_file(work,receipt).read_text().splitlines():
        k,sep,v=line.partition('=')
        g.need(sep and k in expected and k not in actual,'unexpected PPSSPP SDK metadata field')
        actual[k]=v
    g.need(actual==expected,'PPSSPP SDK metadata differs from pinned Buildroot path')
    return host,triple,stage

def ppsspp_sdk_closure(work,binary,direct,engine='ppsspp-sa'):
    """Resolve the linked ARM64 dependency set only within this build's SDK."""
    import stat
    # Pinned Buildroot package-only builds deliberately do not run
    # staging-finalize, so out/staging may legitimately be missing. Use
    # exact live Make metadata and canonical target sysroot instead.
    host,triple,stage=ppsspp_sdk_metadata(work,engine)
    g.need(host.is_dir() and host.resolve(strict=True)==host and host.is_relative_to(work),
           'unexpected PPSSPP host SDK')
    g.need(stage.is_dir() and stage.resolve(strict=True)==stage and stage.is_relative_to(host),
           'unexpected PPSSPP staging SDK')
    alias=work/'out/staging'
    if alias.exists() or alias.is_symlink():
        g.need(alias.resolve(strict=True)==stage,'PPSSPP staging link disagrees with exact SDK')
    cc=host/'bin/aarch64-linux-gcc'
    g.need(cc.is_file() and cc.resolve(strict=True).is_relative_to(host) and os.access(cc,os.X_OK),
           'unexpected PPSSPP cross compiler')
    # The actual package link already used the external cross wrapper.
    # Do not add a new compiler invocation to this read-only verifier.
    print(('PPSSPP_SDK_PATH ' if engine in PPSSPP_ENGINES else 'ARMSX2_SDK_PATH ')+g.canon({'triple':triple,'stage_relative':stage.relative_to(work).as_posix(),
          'staging_alias_present':alias.exists() or alias.is_symlink()}).decode(),flush=True)
    libdirs=('lib','usr/lib','lib64','usr/lib64')
    def staged_path(rel):
        # Resolve target-root absolute symlinks as a chroot would, never host /lib.
        pending=list(PurePosixPath(rel).parts);parts=[];hops=0
        g.need(pending and pending[0]!='/', 'not a target-relative path')
        while pending:
            n=pending.pop(0)
            if n in ('','.'):continue
            if n=='..':
                g.need(parts,'staging symlink escapes target root');parts.pop();continue
            p=stage.joinpath(*parts,n)
            try:mode=p.lstat().st_mode
            except FileNotFoundError:return None
            if stat.S_ISLNK(mode):
                hops+=1;g.need(hops<=32,'staging symlink loop')
                value=os.readlink(p)
                g.need(value and not re.search(r'[\\\x00-\x1f\x7f]',value) and '//' not in value,
                       'unsafe staging symlink')
                v=list(PurePosixPath(value).parts)
                if v[0]=='/':parts=[];v=v[1:]
                pending=v+pending
            else:
                g.need(not pending or stat.S_ISDIR(mode),'non-directory SDK path component')
                parts.append(n)
        p=stage.joinpath(*parts)
        g.need(p.resolve(strict=True)==p and p.is_relative_to(stage),'SDK path escaped')
        return p
    def token(n):
        g.need(isinstance(n,str) and g.TOKEN.fullmatch(n) and n not in ('.','..'),'unsafe DT_NEEDED/SONAME')
        return n
    def needed(text):
        return {token(n) for n in re.findall(r'\(NEEDED\).*?\[([^\]]+)\]',text)}
    def provider(n):
        candidates={}
        for d in libdirs:
            p=staged_path(d+'/'+token(n))
            if p is not None:
                g.need(p.is_file(),'SDK provider is not regular '+n)
                candidates[p]=g.file_digest(p)
        g.need(candidates,'missing staged SDK provider '+n)
        g.need(len(set(candidates.values()))==1,'ambiguous staged SDK provider '+n)
        p=sorted(candidates,key=lambda q:q.relative_to(stage).as_posix())[0]
        return p,candidates[p]
    fixed={staged_path(d) for d in libdirs}-{None}
    violations=[]
    # Exact package-only staging evidence, never a runtime search rule.
    diagnostic_prefix='PPSSPP' if engine in PPSSPP_ENGINES else 'ARMSX2'
    def path_violation(n,p,sha,value,reason):
        # This is evidence, never an input to provider lookup. Continue only
        # through the fixed canonical SDK directories; final result refuses.
        row={'soname':n,'path':p.relative_to(stage).as_posix(),'sha256':sha,
             'rpath':value,'reason':reason,'scope':'not admitted'}
        violations.append(row)
        print(diagnostic_prefix+'_SDK_RPATH_VIOLATION '+g.canon(row).decode(),flush=True)
    def paths(text,p,n,sha):
        found=[]
        staging_only=[]
        for _,raw in re.findall(r'\((RPATH|RUNPATH)\).*?\[([^\]]*)\]',text):
            for value in raw.split(':'):
                # Actual PPSSPP and ARMSX2 (libcurl.so.4) package-only links produced this exact absolute
                # staging RPATH in a provider. It is never a sealed-runtime path.
                if engine in PPSSPP_ENGINES|{'armsx2'} and value==str(stage/'usr/lib'):
                    if staged_path('usr/lib')!=stage/'usr/lib' or stage/'usr/lib' not in fixed:
                        path_violation(n,p,sha,value,'unexpected canonical staging-only SDK library directory');found.append(value);continue
                    evidence={'soname':n,'path':p.relative_to(stage).as_posix(),'sha256':sha,
                              'rpath':value,'scope':'staging-only; not sealed-root or runtime approved'}
                    print(diagnostic_prefix+'_SDK_STAGING_RPATH '+g.canon(evidence).decode(),flush=True)
                    staging_only.append(value);found.append(value);continue
                m=re.fullmatch(r'(?:\$ORIGIN|\$\{ORIGIN\})(?:/([A-Za-z0-9._/+~-]+))?',value)
                if not m:
                    path_violation(n,p,sha,value,'unsafe SDK RPATH/RUNPATH');found.append(value);continue
                rel=p.parent.relative_to(stage).as_posix()
                if m[1]:rel+='/'+m[1]
                try:resolved=staged_path(rel)
                except (OSError,ValueError) as error:
                    path_violation(n,p,sha,value,str(error));found.append(value);continue
                if resolved not in fixed:path_violation(n,p,sha,value,'SDK RPATH outside fixed provider dirs')
                found.append(value)
        return found,staging_only
    interp=subprocess.check_output(['readelf','-W','-l',str(binary)],text=True)
    loader='/lib/ld-linux-aarch64.so.1'
    g.need(re.findall(r'Requesting program interpreter:\s*([^\]]+)\]',interp)==[loader],
           'unexpected PPSSPP target program interpreter')
    loader_name=loader.rsplit('/',1)[-1]
    ld=staged_path(loader[1:]);g.need(ld is not None and ld.is_file(),'target loader missing')
    todo=set(direct)|{loader_name};seen={}
    dynamic_vulkan='libvulkan.so.1' if engine=='ppsspp-sa-vulkan' else None
    # Native PPSSPP VulkanLoader dlopens this SONAME, so it may be absent
    # from DT_NEEDED. Resolve it only in the matching exact target SDK.
    if dynamic_vulkan:todo.add(dynamic_vulkan)
    while todo:
        g.need(len(todo|set(seen))<=256,'SDK provider closure exceeds bound')
        n=min(todo);todo.remove(n)
        if n in seen:continue
        p,sha=provider(n)
        if n==loader_name:g.need(p==ld or sha==g.file_digest(ld),'SDK loader identity mismatch')
        text=subprocess.check_output(['readelf','-W','-h','-d',str(p)],text=True)
        g.need(re.search(r'Class:\s+ELF64',text) and re.search(r'Machine:\s+AArch64',text) and
               re.search(r'Type:\s+DYN',text),'wrong staged SDK provider ABI '+n)
        sonames=re.findall(r'\(SONAME\).*?\[([^\]]+)\]',text)
        g.need(sonames==[n] or (n==loader_name and not sonames),'wrong staged SDK SONAME '+n)
        if n==dynamic_vulkan:
            exports=subprocess.check_output(['readelf','-W','--dyn-syms',str(p)],text=True)
            g.need(any(re.search(r'\bvkGetInstanceProcAddr(?:@@?\S+)?$',l) and ' UND ' not in l for l in exports.splitlines()),
                   'missing actual staged Vulkan loader export vkGetInstanceProcAddr')
            print('PPSSPP_VULKAN_DYNAMIC_LOADER '+g.canon({'soname':n,'path':p.relative_to(stage).as_posix(),'sha256':sha,
                 'defined_export':'vkGetInstanceProcAddr','scope':'matching staged loader only; no ICD, lease or runtime proof'}).decode(),flush=True)
        deps=needed(text)
        rpaths,staging_only=paths(text,p,n,sha)
        seen[n]={'soname':n,'path':p.relative_to(stage).as_posix(),'sha256':sha,
                 'bytes':p.stat().st_size,'needed':sorted(deps),'rpath':rpaths}
        if staging_only:seen[n]['staging_only_rpath']=staging_only
        todo|=deps-set(seen)
    rows=[seen[n] for n in sorted(seen)]
    result={'scope':'matching Buildroot target staging SDK only; no sealed-root or runtime proof',
            'direct':sorted(direct),'interpreter':loader,'providers':rows,
            'providers_sha256':g.digest(g.canon(rows))}
    if dynamic_vulkan:
        result['dynamic_vulkan_loader']={'soname':dynamic_vulkan,'sha256':seen[dynamic_vulkan]['sha256'],
            'path':seen[dynamic_vulkan]['path'],'defined_export':'vkGetInstanceProcAddr','scope':'matching staged loader only; dlopen dependency, no ICD/lease/runtime proof'}
    if violations:
        result.update(scope='matching Buildroot target staging SDK diagnostic only; RPATH not qualified; no sealed-root or runtime proof',
                      rpath_policy_violations=violations,rpath_policy_violations_sha256=g.digest(g.canon(violations)))
    print(diagnostic_prefix+'_SDK_CLOSURE '+g.canon(result).decode(),flush=True)
    g.need(not violations,diagnostic_prefix+' SDK RPATH policy violations: '+(violations[0]['reason'] if violations else ''))
    return result
def ppsspp_vulkan_compiled_checks(work,build,binary):
    """Native Vulkan + GLES fallback compile/link witness; never execute SDL."""
    m=scope('ppsspp-sa-vulkan',work);superdrastic_compile_admission('ppsspp-sa-vulkan','package-only',m)
    host,triple,stage=ppsspp_sdk_metadata(work,'ppsspp-sa-vulkan')
    g.need(host.is_dir() and host.resolve(strict=True)==host and stage.is_dir() and stage.resolve(strict=True)==stage and stage.is_relative_to(host),'wrong PPSSPP Vulkan SDK')
    root=build/'banana-ppsspp-sa202-facf1f401c5fe1cf56c66463352c80ec1f2f7419'; croot=root/'buildroot-build'
    nm=host/'bin/aarch64-linux-nm';g.need(nm.is_file() and nm.resolve(strict=True).is_relative_to(host) and os.access(nm,os.X_OK),'missing exact SDK symbol reader')
    expected={
      'VulkanLoader.cpp.o':('VulkanMayBeAvailable()','VulkanLoad('),
      'VulkanContext.cpp.o':('VulkanContext::CreateInstance(','VulkanContext::CreateDevice(','VulkanContext::InitSurface('),
      'thin3d_vulkan.cpp.o':('Draw::T3DCreateVulkanContext(',),
      'VulkanGraphicsContext.cpp.o':('VulkanGraphicsContext::InitAPI(',),
      'GlslangToSpv.cpp.o':('glslang::GlslangToSpv(',),
      'SpvBuilder.cpp.o':('spv::Builder::',),
    }
    def symbols(p):return subprocess.check_output([str(nm),'-C','--defined-only',str(p)],text=True)
    records={}
    for name,required in expected.items():
        paths=[p for p in croot.rglob(name) if p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(croot)]
        g.need(len(paths)==1,'missing/ambiguous actual Vulkan object '+name);p=paths[0]
        h=subprocess.check_output(['/usr/bin/readelf','-W','-h',str(p)],text=True)
        g.need(re.search(r'Class:\s+ELF64',h) and re.search(r'Machine:\s+AArch64',h) and re.search(r'Type:\s+REL',h),'wrong native Vulkan object ABI '+name)
        sym=symbols(p);g.need(all(x in sym for x in required),'missing actual native Vulkan object symbols '+name)
        records[name]={'path':p.relative_to(croot).as_posix(),'sha256':g.file_digest(p),'defined_symbols':list(required)}
    linked=symbols(binary); required=[x for values in expected.values() for x in values if x!='spv::Builder::']+['glslang::InitializeProcess(']
    g.need(all(x in linked for x in required),'missing linked native Vulkan/shader translator symbols')
    # VulkanLoader dlopens libvulkan.so.1; a DT_NEEDED entry is not required.
    # Actual per-source compiler arguments may not define a desktop/full-card WSI macro.
    commands=json.loads(g.safe_file(croot,'compile_commands.json').read_text());wanted={x.removesuffix('.o') for x in expected}|{'SDLUtil.cpp'};observed={}
    deny=re.compile(r'^(?:-D)?(?:VK_USE_PLATFORM_(?:XLIB|XCB|WAYLAND|DISPLAY)_KHR|USE_VULKAN_DISPLAY_KHR|USE_WAYLAND_WSI|USING_X11_VULKAN)(?:=.*)?$')
    for row in commands:
        source=Path(row['file']);name=source.name
        if name not in wanted:continue
        g.need(source.is_absolute() and source.resolve(strict=True).is_relative_to(root) and name not in observed,'unexpected Vulkan compile command source '+name)
        argv=row.get('arguments') or shlex.split(row['command']);g.need(isinstance(argv,list) and all(isinstance(x,str) for x in argv),'invalid Vulkan compile command')
        g.need(not any(deny.fullmatch(x) for x in argv),'unqualified desktop/full-card Vulkan WSI compiler macro '+name)
        observed[name]=g.digest(g.canon(argv))
    g.need(set(observed)==wanted,'missing native Vulkan/SDL compile command evidence')
    sdlroot=build/'banana-sdl3-3.4.10/buildroot-build';sc=g.safe_file(sdlroot,'CMakeCache.txt').read_text()
    for k,v in {'SDL_VULKAN':'ON','SDL_KMSDRM':'ON','SDL_OPENGLES':'ON','SDL_OPENGL':'OFF','SDL_X11':'OFF','SDL_WAYLAND':'OFF','SDL_ALSA':'ON'}.items():
        g.need(re.findall(r'^'+k+r':[^=]*=(.*)$',sc,re.M)==[v],'wrong SDL3 Vulkan/KMS flag '+k)
    header=g.safe_file(sdlroot,'CMakeFiles/SDL_build_config.h.intermediate');lines=set(header.read_text().splitlines())
    for k in ('SDL_VIDEO_VULKAN','SDL_VIDEO_DRIVER_KMSDRM','SDL_VIDEO_OPENGL_ES2','SDL_AUDIO_DRIVER_ALSA'):
        g.need('#define '+k+' 1' in lines,'missing actual SDL3 Vulkan/GLES/KMS/ALSA feature '+k)
    sdl=(stage/'usr/lib/libSDL3.so.0').resolve(strict=True);g.need(sdl.is_file() and sdl.is_relative_to(stage),'missing exact staged SDL3')
    sym=subprocess.check_output(['/usr/bin/readelf','-W','--dyn-syms',str(sdl)],text=True)
    exports=('SDL_Vulkan_LoadLibrary','SDL_Vulkan_GetInstanceExtensions','SDL_Vulkan_CreateSurface')
    g.need(all(any(re.search(r'\b'+n+r'(?:@@?\S+)?$',l) and ' UND ' not in l for l in sym.splitlines()) for n in exports),'missing actual staged SDL3 Vulkan ABI exports')
    h=subprocess.check_output(['/usr/bin/readelf','-W','-h','-d',str(sdl)],text=True)
    g.need(re.search(r'Class:\s+ELF64',h) and re.search(r'Machine:\s+AArch64',h) and not any(re.fullmatch(r'lib(?:X[A-Za-z0-9_-]*|xcb(?:-[A-Za-z0-9_-]+)?|wayland-(?:client|egl))\.so(?:\.[0-9]+)*',x) for x in re.findall(r'\(NEEDED\).*?\[([^\]]+)\]',h)),'wrong staged SDL3 ABI or direct desktop dependency')
    # The emulator itself is never installed; the reviewed SDL3 dependencies
    # may be staged for link only. No SDL whole-card/KHR display runtime proof.
    names={'ppssppsdl','ppsspp','ppsspp-sdl'};target=work/'out/target';size=binary.stat().st_size;digest=g.file_digest(binary)
    for base in (stage,target):
        for p in base.rglob('*'):
            g.need(p.name.lower() not in names,'unexpected PPSSPP emulator installation')
            if p.is_file() and not p.is_symlink() and p.stat().st_size==size:g.need(g.file_digest(p)!=digest,'PPSSPP installed under another name')
    g.need(not any((target/'usr/lib').glob('libSDL3.so*')) and not (target/'usr/share/ppsspp').exists(),'unexpected SDL3 runtime or PPSSPP assets in target')
    result={'scope':'actual ARM64 Vulkan/GLES source compile/link only; no display lease, runtime or installation','engine':'ppsspp-sa-vulkan','objects':records,'linked_symbols':required,'compile_command_sha256':observed,'sdl3_sha256':g.file_digest(sdl),'sdl3_header_sha256':g.file_digest(header),'sdl3_vulkan_exports':list(exports),'direct_full_card_display_admitted':False}
    print('PPSSPP_VULKAN_COMPILE_FEATURES '+g.canon(result).decode(),flush=True)

def armsx2_compiled_checks(work,build,p):
    """Qualify actual ARM64 link/feature objects, never execute the candidate."""
    host,triple,stage=ppsspp_sdk_metadata(work,engine='armsx2')
    g.need(host.is_dir() and host.resolve(strict=True)==host and stage.is_dir() and stage.resolve(strict=True)==stage,
           'unexpected ARMSX2 SDK path')
    root=build/'banana-armsx2-28dba6071d25398032d830eda9ce3f675ac0e645'
    croot=root/'buildroot-build'
    cache=g.safe_file(root,'buildroot-build/CMakeCache.txt').read_text()
    private=root/'banana-clang17';receipt=json.loads(g.safe_file(root,'banana-clang17/receipt.json').read_text())
    rights_record=rights('armsx2',work,scope('armsx2',work))['host_compiler_review']
    g.need(receipt['scope']=='isolated ARM64 compiler ABI/link witness; no target execution or installation' and
           receipt['target']==triple and receipt['host_version']=='1:17.0.6-9ubuntu1' and
           receipt['preserved_registers']==list(range(9,16)) and receipt['host_lock_sha256']==rights_record['source_lock_sha256'],
           'missing exact ARMSX2 Clang preserve_most ABI witness')
    for k,n in [('CMAKE_C_COMPILER','cc'),('CMAKE_CXX_COMPILER','cxx')]:
        wrapper=g.safe_file(private,n);g.need(g.file_digest(wrapper)==receipt['wrapper_sha256'][n] and
            re.findall(r'^'+k+r':[^=]*=(.*)$',cache,re.M)==[str(wrapper)],'wrong actual ARMSX2 private compiler '+k)
    for suffix in ('C','CXX'):
        docs=list(croot.glob('CMakeFiles/*/CMake'+suffix+'Compiler.cmake'))
        g.need(len(docs)==1 and re.search(r'^set\(CMAKE_'+suffix+r'_COMPILER_ID "Clang"\)$',docs[0].read_text(),re.M) and
               re.search(r'^set\(CMAKE_'+suffix+r'_COMPILER_VERSION "17\.0\.6"\)$',docs[0].read_text(),re.M),
               'wrong actual ARMSX2 Clang compiler ID/version '+suffix)
    for n,k in [('preserve-most','elf_sha256'),('preserve-most.o','object_sha256'),('driver.log','driver_sha256'),('preserve-most.asm','disassembly_sha256')]:
        g.need(g.file_digest(g.safe_file(private,n))==receipt[k],'changed Clang ABI witness '+n)
    for k in ('CMAKE_EXE_LINKER_FLAGS','CMAKE_SHARED_LINKER_FLAGS','CMAKE_MODULE_LINKER_FLAGS'):
        v=re.findall(r'^'+k+r':[^=]*=(.*)$',cache,re.M)
        g.need(len(v)==1 and all(x in v[0].split() for x in ('--ld-path=/usr/bin/ld.lld-17','--rtlib=libgcc','--unwindlib=libgcc')),'wrong actual ARMSX2 linker flags '+k)
    print('ARMSX2_CLANG17_ABI '+g.canon(receipt).decode(),flush=True)
    expected={'ENABLE_TESTS':'OFF','ENABLE_RECOMPILER_TEST_HOOKS':'OFF','ENABLE_QT_UI':'OFF',
              'ENABLE_QT_DEBUGGER':'OFF','ENABLE_SDL_FRONTEND':'ON','ENABLE_LIBRETRO':'OFF',
              'ENABLE_GSRUNNER':'OFF','ENABLE_VURUNNER':'OFF','ENABLE_EERUNNER':'OFF',
              'LTO_PCSX2_CORE':'OFF','USE_OPENGL':'ON','USE_GLES':'ON','USE_VULKAN':'ON',
              'ARMSX2_ENABLE_LSFG':'ON','X11_API':'OFF','WAYLAND_API':'OFF',
              'BUNDLE_EMOJI_FONT':'OFF','ENABLE_MOBILE_GAMEDB_OVERLAY':'OFF',
              'ARMSX2_EMBED_RESOURCES':'OFF','ARMSX2_EMBED_PATCHES':'OFF',
              'PLUTOVG_BUILD_EXAMPLES':'OFF','PLUTOSVG_BUILD_EXAMPLES':'OFF','PLUTOSVG_ENABLE_FREETYPE':'ON',
              'BUILD_SHARED_LIBS':'OFF','CMAKE_SKIP_RPATH':'ON',
              'SHADERC_LIBRARY':str(stage/'usr/lib/libshaderc_combined.a'),
              'SHADERC_INCLUDE_DIR':str(stage/'usr/include')}
    for k,v in expected.items():
        g.need(re.findall(r'^'+re.escape(k)+r':[^=]*=(.*)$',cache,re.M)==[v],'ARMSX2 CMake flag mismatch '+k)
    # Actual SDL3 staging Vulkan configuration was selected only in ARMSX2.
    sc=g.safe_file(build,'banana-sdl3-3.4.10/buildroot-build/CMakeCache.txt').read_text()
    g.need(re.findall(r'^SDL_VULKAN:[^=]*=(.*)$',sc,re.M)==['ON'],'ARMSX2 SDL Vulkan not configured')
    header=g.safe_file(build,'banana-sdl3-3.4.10/buildroot-build/CMakeFiles/SDL_build_config.h.intermediate').read_text()
    g.need('#define SDL_VIDEO_VULKAN 1' in header.splitlines(),'ARMSX2 SDL Vulkan not built')
    static=g.safe_file(stage,'usr/lib/libshaderc_combined.a')
    with static.open('rb') as f:g.need(f.read(8)==b'!<arch>\n','not actual static shaderc archive')
    archive_elf=subprocess.check_output(['readelf','-W','-h',str(static)],text=True)
    classes=re.findall(r'Class:\s+(\S+)',archive_elf);machines=re.findall(r'Machine:\s+([^\n]+)',archive_elf)
    g.need(classes and len(classes)==len(machines) and set(classes)=={'ELF64'} and {m.strip() for m in machines}=={'AArch64'},
           'ARMSX2 static shaderc provider ABI')
    g.need(not any((stage/'usr/lib').glob('libshaderc_shared.so*')),'unexpected shared shaderc SDK')
    objects={}
    for name in ('GSLsfg.cpp.o','FrameGen.cpp.o','LsfgTranslate.cpp.o','dxbc_translate.cpp.o'):
        found=[f for f in croot.rglob(name) if f.is_file() and not f.is_symlink() and f.resolve().is_relative_to(croot)]
        g.need(len(found)==1,'missing/ambiguous compiled LSFG object '+name)
        h=subprocess.check_output(['readelf','-W','-h',str(found[0])],text=True)
        g.need(re.search(r'Class:\s+ELF64',h) and re.search(r'Machine:\s+AArch64',h) and re.search(r'Type:\s+REL',h),
               'wrong LSFG object ABI '+name)
        objects[name]=g.file_digest(found[0])
    # Look for actual definitions, not just a header or imported undefined symbol.
    required={'GSLsfg::PresentWithGeneration(':False,'armsx2::dxbc::translate_compute(':False,
              'shaderc_compile_into_spv':False}
    proc=subprocess.Popen(['readelf','-W','-s','--demangle',str(p)],stdout=subprocess.PIPE,text=True)
    try:
        for line in proc.stdout:
            if re.search(r'\bUND\b',line):continue
            for key in required:
                if key in line:required[key]=True
    finally:
        proc.stdout.close();g.need(proc.wait()==0,'ARMSX2 actual linked symbols unreadable')
    g.need(all(required.values()),'missing linked ARMSX2/LSFG/static shaderc symbols '+str(required))
    # This is read-only evidence, not a launch. The exact patched source and
    # retained binary guard prohibit startup, DRM master, PCM, BIOS and DLL.
    import mmap
    with p.open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as m:
        g.need(m.find(b'ARMSX2 source/link qualification only; runtime is not admitted.')>=0,'ARMSX2 compile-only guard missing')
    result={'scope':'ARM64 compile/link only; native LSFG capability not admitted; no runtime or device proof',
            'cmake_flags':{k:('target-staging:'+Path(v).relative_to(stage).as_posix() if k.startswith('SHADERC_') else v) for k,v in expected.items()},
            'static_shaderc_sha256':g.file_digest(static),'static_shaderc_members':len(classes),
            'lsfg_objects_sha256':objects,'linked_symbols':required,'runtime_guard_present':True}
    print('ARMSX2_COMPILE_FEATURES '+g.canon(result).decode(),flush=True)
def superdrastic_compiled_checks(work,p,deps):
    m=scope('superdrastic',work)
    superdrastic_compile_admission('superdrastic','package-only',m)
    q=g.safe_file(work/'out/build','duo-superdrastic-witness-38ddea84c8326b3ef298afa0307957fb971e5e39/libsuperdrastic-witness.so')
    g.need(p==q,'unexpected companion ELF path')
    # Static readelf only: ET_DYN, AArch64, SDL exports, no runtime path.
    # Never dlopen, execute, or test an upstream DRM-master constructor.
    verifier=g.safe_file(work/'source','buildroot/package/duo-superdrastic-witness/verify-elf.py')
    host,triple,stage=ppsspp_sdk_metadata(work,engine='superdrastic')
    g.need(host.is_dir() and host.resolve(strict=True)==host and host.is_relative_to(work) and
           stage.is_dir() and stage.resolve(strict=True)==stage and stage.is_relative_to(host),
           'unexpected SuperDraStic SDK path')
    subprocess.run([sys.executable,'-B',str(verifier),str(q),'/usr/bin/readelf',str(stage)],check=True)
    headers=subprocess.check_output(['/usr/bin/readelf','-W','-l',str(q)],text=True)
    g.need('INTERP' not in headers and 'Requesting program interpreter:' not in headers,
           'companion must not be an executable')
    superdrastic_install_guard(work,q)
    print('PASS exact SuperDraStic companion-only static ELF witness; no engine, execution, target or staging install')
def superdrastic_install_guard(work,q):
    out=work/'out';host,triple,stage=ppsspp_sdk_metadata(work,engine='superdrastic')
    target=(out/'target').resolve(strict=True)
    g.need(host.is_dir() and host.resolve(strict=True)==host and host.is_relative_to(work) and
           stage.is_dir() and stage.resolve(strict=True)==stage and stage.is_relative_to(host) and
           target==out/'target' and target.is_dir(),'unexpected Buildroot staging/target identity')
    # Package-only builds do not execute staging-finalize. If an alias
    # exists it must resolve to this exact printed/pinned target sysroot.
    alias=out/'staging'
    if alias.exists() or alias.is_symlink():
        g.need(alias.resolve(strict=True)==stage,'SuperDraStic staging alias differs from exact SDK')
    blocked=re.compile(r'^(?:drastic(?:[-_.].*)?|superdrastic(?:[-_.].*)?|lib(?:superdrastic|dsflip|drastouch)(?:[-_.].*)?)$',re.I)
    witness_sha=g.file_digest(q);witness_size=q.stat().st_size
    for root in (stage,target):
        for f in root.rglob('*'):
            g.need(not blocked.fullmatch(f.name),'unexpected SuperDraStic install/runtime payload '+f.name)
            if f.is_symlink():
                g.need(f.resolve(strict=False)!=q,'companion symlink installed')
            elif f.is_file() and f.stat().st_size==witness_size:
                g.need(g.file_digest(f)!=witness_sha,'companion bytes installed under unexpected name')
def elf(engine,work):
    g.need(scope(engine,work)['intent']=='package-only','no package review');g.verify_materialized(work)
    build=work/'out/build'
    prefix={
      'bananads':'bananads-b735f96b3acf8bfaba12004c7a7d53a3e95d5355','easyrpg':'duo-easyrpg-player-409a0bff37f0049f93286ee2019d851301eb7506',
      'kyuhachi':'banana-kyuhachi-0.8.1-banana-0.7.53','gbads':'banana-gbads-2b7130a3b9499c699ca67a2714766ed409339a89',
      'ppsspp-sa':'banana-ppsspp-sa202-facf1f401c5fe1cf56c66463352c80ec1f2f7419',
      'ppsspp-sa-vulkan':'banana-ppsspp-sa202-facf1f401c5fe1cf56c66463352c80ec1f2f7419',
      'duckstation-legacy':'banana-duckstation-legacy-bfa792ddbff11c102521124f235ccb310cac6e6a',
      'armsx2':'banana-armsx2-28dba6071d25398032d830eda9ce3f675ac0e645',
       'superdrastic':'duo-superdrastic-witness-38ddea84c8326b3ef298afa0307957fb971e5e39'}[engine]
    names={'bananads':['bananads','bananads-tests'],'easyrpg':['easyrpg-player'],'kyuhachi':['kyuhachi-x'],
           'gbads':['gba-ds'],'ppsspp-sa':['PPSSPPSDL'],'ppsspp-sa-vulkan':['PPSSPPSDL'],'duckstation-legacy':['duckstation-nogui'],'armsx2':['armsx2-sdl'],'superdrastic':['libsuperdrastic-witness.so']}[engine]
    if engine in PPSSPP_ENGINES:
        cache=g.safe_file(build,prefix+'/buildroot-build/CMakeCache.txt').read_text()
        native={'LIBRETRO':'OFF','VULKAN':'OFF','USING_GLES2':'ON','USE_SYSTEM_FFMPEG':'ON',
                'USING_FBDEV':'ON','USING_EGL':'OFF','USING_X11_VULKAN':'OFF',
                'PPSSPP_NO_X11':'ON','CMAKE_DISABLE_FIND_PACKAGE_X11':'TRUE'}
        if engine=='ppsspp-sa-vulkan':
            native.update(VULKAN='ON',USE_WAYLAND_WSI='OFF',USE_VULKAN_DISPLAY_KHR='OFF',
                          CMAKE_DISABLE_FIND_PACKAGE_Wayland='TRUE',CMAKE_EXPORT_COMPILE_COMMANDS='ON',CMAKE_SKIP_RPATH='ON')
        for k,v in native.items():
            g.need(re.findall(r'^'+re.escape(k)+r':[^=]*=(.*)$',cache,re.M)==[v],'standalone CMake flag mismatch '+k)
        print('PPSSPP_NATIVE_CACHE '+g.canon(native).decode(),flush=True)
    if engine=='duckstation-legacy':
        cache=g.safe_file(build,prefix+'/buildroot-build/CMakeCache.txt').read_text()
        expected={'BUILD_QT_FRONTEND':'OFF','BUILD_NOGUI_FRONTEND':'ON','ENABLE_CUBEB':'OFF','ENABLE_DISCORD_PRESENCE':'OFF','ENABLE_CHEEVOS':'OFF','ENABLE_OPENGL':'ON','ENABLE_VULKAN':'OFF','USE_X11':'OFF','USE_WAYLAND':'OFF','USE_EGL':'ON','USE_DRMKMS':'ON','USE_FBDEV':'OFF','USE_EVDEV':'OFF','USE_DBUS':'OFF','USE_SDL2':'ON'}
        for k,v in expected.items():
            g.need(re.search(r'^'+k+r':[^=]*='+v+r'$',cache,re.M),'legacy standalone CMake flag mismatch '+k)
    for i,name in enumerate(names):
        candidates=[]
        for p in (build/prefix).rglob(name):
            if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(build):continue
            with p.open('rb') as h:
                if h.read(4)==b'\x7fELF':candidates.append(p)
        g.need(len(candidates)==1,'missing/ambiguous compiled ELF '+name);p=candidates[0]
        text=subprocess.check_output(['readelf','-W','-h','-d',str(p)],text=True)
        g.need(re.search(r'Class:\s+ELF64',text) and re.search(r'Machine:\s+AArch64',text) and
               re.search(r'Type:\s+(EXEC|DYN)',text) and not re.search(r'\((?:RPATH|RUNPATH)\)',text),'unqualified ELF ABI '+name)
        deps=set(re.findall(r'\(NEEDED\).*?\[([^\]]+)\]',text))
        g.need(i>0 or PROVIDERS[engine]<=deps,'expected native dependency absent '+name)
        if engine in PPSSPP_ENGINES:
            forbidden=sorted(x for x in deps if re.fullmatch(r'lib(?:X[A-Za-z0-9_-]*|xcb(?:-[A-Za-z0-9_-]+)?|wayland-(?:client|egl))\.so(?:\.[0-9]+)*',x))
            g.need(not forbidden,'unexpected direct desktop display dependency '+str(forbidden))
        if engine=='armsx2':
            forbidden=sorted(x for x in deps if re.fullmatch(r'lib(?:X[A-Za-z0-9_-]*|xcb(?:-[A-Za-z0-9_-]+)?|wayland-(?:client|egl)|Qt[0-9][A-Za-z0-9_-]*|shaderc(?:_shared)?)\.so(?:\.[0-9]+)*',x))
            g.need(not forbidden,'unexpected ARMSX2 desktop/Qt/shared shaderc dependency '+str(forbidden))
        # Independent compiled ELF receipt survives a later separate SDK
        # closure failure; the final package PASS remains after all guards.
        print(json.dumps({'engine':engine,'elf':name,'bytes':p.stat().st_size,'sha256':g.file_digest(p),'machine':'AArch64',
                          'needed':sorted(deps),'scope':'source-compile-link-only'},sort_keys=True),flush=True)
        if engine in PPSSPP_ENGINES:
            if engine=='ppsspp-sa-vulkan':ppsspp_vulkan_compiled_checks(work,build,p)
            ppsspp_sdk_closure(work,p,deps,engine)
        if engine=='armsx2':
            armsx2_compiled_checks(work,build,p)
            ppsspp_sdk_closure(work,p,deps,engine='armsx2')
        if engine=='superdrastic':superdrastic_compiled_checks(work,p,deps)
    target=work/'out/target'
    forbidden=['usr/bin/bananads','usr/lib/superdrastic','usr/share/drastic','etc/banana/update-enabled',
               'usr/share/banana/duolite/bananads-native-pilot','usr/share/banana/duolite/easyrpg-pilot',
               'usr/lib/banana/duolite-easyrpg/easyrpg/easyrpg-player','usr/lib/banana/kyuhachix/runtime-0.8.1-duolite/trial-ready',
               'usr/lib/banana/kyuhachix/runtime-0.8.1-duolite/kyuhachi-x','usr/lib/libretro/ppsspp_libretro.so','usr/bin/duckstation-nogui','usr/bin/duckstation-qt','usr/lib/libretro/duckstation_libretro.so']
    if engine=='armsx2':
        forbidden+=['usr/bin/armsx2-sdl','usr/bin/pcsx2-sdl','usr/bin/pcsx2-qt','usr/lib/libshaderc_combined.a',
                    'usr/lib/libretro/armsx2_libretro.so','usr/share/PCSX2','usr/share/armsx2']
        g.need(not any((target/'usr/lib').glob('libSDL3.so*')) and
               not any((target/'usr/lib').glob('libshaderc_shared.so*')) and
               not any(p.name.lower()=='lossless.dll' for p in target.rglob('*')),
               'unexpected ARMSX2 staging/owner asset in target')
    g.need(not any(os.path.lexists(target/p) for p in forbidden),'unexpected SA install/runtime marker')
    for p in ('lib/firmware','usr/lib/firmware'):
        d=target/p;g.need(not d.is_symlink() and (not d.exists() or not any(d.rglob('*'))),'firmware created')
    images=work/'out/images';g.need(not images.exists() or not any(images.iterdir()),'unexpected image')
    print('PASS selected ARM64 SA package source/link only',engine)
if __name__=='__main__':
    try:
        phase,engine=sys.argv[1:3];g.need(engine in B,'unknown standalone engine')
        if phase=='stage' and len(sys.argv)==8:stage(engine,sys.argv[3],Path(sys.argv[4]),sys.argv[5],sys.argv[6],Path(sys.argv[7]))
        elif phase=='legal-witness' and len(sys.argv)==5:legal_witness(engine,Path(sys.argv[3]).resolve(strict=True),sys.argv[4])
        elif len(sys.argv)==4:
            work=Path(sys.argv[3]).resolve(strict=True)
            if phase=='package':scope(engine,work);print(B[engine][0])
            elif phase=='source-packages':scope(engine,work);print('\n'.join(PKGS[engine]))
            elif phase=='config-check':config_check(engine,work)
            elif phase=='witness-graph':witness_graph(engine,work)
            elif phase=='closure-witness':closure_witness(engine,work)
            elif phase=='witness-downloads':witness_downloads(engine,work)
            elif phase=='armsx2-cache-check':armsx2_cache_check(engine,work)
            elif phase=='source-only-https-seed':source_only_https_seed(engine,work)
            elif phase=='ppsspp-sdk-metadata':
                g.need(engine in PPSSPP_ENGINES,'wrong SDK metadata engine');ppsspp_sdk_metadata(work,engine)
                print('PASS exact PPSSPP Buildroot SDK metadata before compile')
            elif phase=='armsx2-sdk-metadata':
                g.need(engine=='armsx2','wrong SDK metadata engine');ppsspp_sdk_metadata(work,engine)
                print('PASS exact ARMSX2 Buildroot SDK metadata before compile')
            elif phase=='superdrastic-sdk-metadata':
                g.need(engine=='superdrastic','wrong SDK metadata engine');ppsspp_sdk_metadata(work,engine)
                print('PASS exact SuperDraStic Buildroot SDK metadata before compile')
            elif phase in ('configure','graph','downloads','legal','elf'):globals()[phase](engine,work)
            else:raise ValueError('bad public SA phase')
        else:raise ValueError('bad public SA invocation')
    except (OSError,ValueError,TypeError,KeyError,subprocess.CalledProcessError) as e:
        sys.exit('REFUSED: '+str(e))

#!/usr/bin/env python3
"""Static sealed GPU SA development root verification; never load/launch anything."""
import hashlib,json,os,re,runpy,stat,subprocess,sys
from pathlib import Path,PurePosixPath
HERE=Path(__file__).resolve().parent
installer=runpy.run_path(str(HERE.parent.parent/'buildroot/board/duolite/gpu-sa-development/install.py'))
need=installer['need']; root=installer['root']; staged_path=installer['staged_path']
PREFIX=installer['PREFIX']; MARK=installer['MARK']; MARK_BYTES=installer['MARK_BYTES']
ENGINES=installer['ENGINES']
select_turnip_icd=runpy.run_path(str(HERE.parent.parent/'buildroot/board/duolite/vulkan-qualification/verify-turnip-build.py'))['select_icd']
def digest(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def regular(p,base):return installer['regular'](p,base)
def readelf(p,*flags):
    r=subprocess.run(['/usr/bin/readelf','-W',*flags,str(p)],capture_output=True,text=True,timeout=30,check=True)
    need(not r.stderr,'readelf diagnostics '+p.name);return r.stdout
def parse(text,shared=False,relative='<unidentified>'):
    need(re.search(r'Class:\s+ELF64',text) and re.search(r'Machine:\s+AArch64',text) and re.search(r'Type:\s+'+('DYN' if shared else '(EXEC|DYN)'),text),'not exact AArch64 ELF')
    # Same unconditional denial, with target-relative identity and bounded
    # escaped readelf dynamic tags so the failing provider is actionable.
    forbidden=re.findall(r'\((RPATH|RUNPATH)\)',text)
    if forbidden:
        lines=[l.strip()[:512] for l in text.splitlines() if re.search(r'\((?:RPATH|RUNPATH)\)',l)][:4]
        need(False,'sealed ELF contains RPATH/RUNPATH '+canon({'path':relative,'tags':sorted(set(forbidden)),'entries':lines}).decode())
    if not shared:
        need(re.findall(r'Requesting program interpreter:\s*([^\]]+)\]',text)==['/lib/ld-linux-aarch64.so.1'],'unexpected sealed interpreter')
    needed=sorted(set(re.findall(r'\(NEEDED\).*?\[([^\]]+)\]',text)))
    need(all(re.fullmatch(r'[A-Za-z0-9_.+~-]+',n) and n not in ('.','..') for n in needed),'unsafe sealed SONAME')
    return needed
def export(p,name):
    rows=readelf(p,'--dyn-syms').splitlines()
    need(any(re.search(r'\b'+re.escape(name)+r'(?:@@?\S+)?$',l) and ' UND ' not in l for l in rows),'missing defined sealed export '+name)
def reviewed(work):
    src=work/'source'
    lock_path=regular(src/'tools/duolite/gpu-sa-integrated-lock.json',src)
    lock=json.loads(lock_path.read_text())
    admission=json.loads(regular(work/'gpu-sa-integrated-admission.json',work).read_text())
    need(admission.get('lock_sha256')==digest(lock_path.read_bytes()) and
         admission.get('source_inventory_sha256')==lock.get('source_inventory_sha256') and
         admission.get('scope')=='isolated-owner-clean-gpu-sa-development-root-only','no exact source admission receipt')
    rights_path=regular(src/'docs/DUOLITE-PUBLIC-GPU-SA-INTEGRATED-RIGHTS.json',src)
    rights=json.loads(rights_path.read_text())
    receipt=json.loads(regular(work/'gpu-sa-integrated-legal.json',work).read_text())
    flags={'runtime_admitted':False,'redistribution_admitted':False,'bootable_image':False,
           'ota_admitted':False,'full_card_drm_admitted':False,'assets_bundled':False,'lsfg_dll_bundled':False}
    need(lock.get('schema')=='duolite-public-gpu-sa-integrated-lock-v1' and
         rights.get('schema')=='duolite-public-gpu-sa-integrated-rights-v1' and
         lock.get('scope')==rights.get('scope')=='isolated-owner-clean-gpu-sa-development-root-only' and
         lock.get('rights_sha256')==digest(rights_path.read_bytes()) and
         all(lock.get(k)is v and rights.get(k)is v for k,v in flags.items()),'no exact reviewed GPU SA development admission')
    need(receipt.get('exit_code')==0 and not any(receipt.get('errors',{}).values()) and
         receipt.get('download_graph_sha256')==lock.get('download_graph_sha256')==rights.get('download_graph_sha256') and
         digest(canon(receipt))==lock.get('legal_witness_sha256'),'no matching successful combined legal witness')
    need(lock.get('engines')==rights.get('engines')==sorted(ENGINES),'unexpected GPU SA engines')
    return lock,rights,receipt
def seal(work):
    work=root(work);lock,rights,receipt=reviewed(work)
    out=work/'out';target=root(out/'target');image=regular(out/'images/rootfs.squashfs',out)
    names={p.name for p in (out/'images').iterdir()}
    need(names<={'rootfs.squashfs','Image','sm6125-retroid-pocket-duo-lite.dtb'} and 'rootfs.squashfs'in names,'unexpected image/release output')
    def packed(rel):
        return subprocess.check_output(['unsquashfs','-cat',str(image),rel],timeout=90)
    need(packed('etc/banana/owner-root-incomplete')==b'duolite-owner-clean-root-not-bootable-v1\n' and packed(MARK)==MARK_BYTES,'missing nonbootable inert marker')
    listing=subprocess.check_output(['unsquashfs','-lln',str(image)],text=True,timeout=180)
    paths={}
    for line in listing.splitlines():
        if 'squashfs-root/' not in line:continue
        entry=line.split('squashfs-root/',1)[1];rel,sep,link=entry.partition(' -> ')
        need(rel not in paths,'duplicate sealed path')
        paths[rel]=(line.split()[0],link if sep else None)
        if rel.startswith(('lib/firmware/','usr/lib/firmware/')):need(line.startswith('d'),'firmware payload in sealed development image')
    forbidden=('etc/banana/update-enabled','etc/banana/duolite-ra-vulkan-qualified',
              'usr/libexec/banana/run-ppsspp-duolite','usr/libexec/banana/run-armsx2-duolite',
              'usr/bin/PPSSPPSDL','usr/bin/armsx2-sdl','usr/share/ppsspp','usr/share/PCSX2','usr/lib/libshaderc_combined.a')
    need(not any(rel==p or rel.startswith(p+'/') for rel in paths for p in forbidden),'unexpected runtime/OTA path')
    need(not any(rel.lower().endswith(('/lossless.dll','/lossless_scaling.dll')) for rel in paths),'proprietary LSFG DLL included')
    need(not any(re.fullmatch(r'usr/lib/libshaderc(?:_shared)?\.so(?:\.[0-9]+)*',rel) for rel in paths),'unexpected shared shaderc runtime')
    registry=packed('etc/banana/systems.conf').decode()
    need(not re.search(r'^\[(?:psp|ps2)\]$',registry,re.M),'GPU SA runtime shelf admitted')
    matched={}
    def match(p):
        p=regular(p,target);rel=p.relative_to(target).as_posix()
        if rel not in matched:
            h=installer['sha'](p);need(paths.get(rel,('?',None))[0].startswith('-') and digest(packed(rel))==h,'sealed bytes differ '+rel);matched[rel]=h
        return matched[rel]
    # Resolve only default canonical target library locations. Every alias in
    # the packed image must resolve to the exact target entry; no RPATH input.
    def provider(n):
        candidates={}
        for d in ('lib','usr/lib','lib64','usr/lib64'):
            aliases=[]
            try:p=staged_path(target,d+'/'+n,aliases)
            except FileNotFoundError:continue
            h=match(p)
            # Validate each real traversed symlink, including merged /usr,
            # against the sealed listing, never follow the host filesystem.
            for rel,value in aliases:
                need(paths.get(rel,('?',None))[0].startswith('l') and paths[rel][1]==value,'sealed provider alias mismatch '+rel)
            candidates[p]=h
        need(candidates and len(set(candidates.values()))==1,'missing/ambiguous sealed provider '+n)
        p=sorted(candidates)[0];return p,candidates[p]
    def closure(binary,extra=(),shared=False):
        direct=parse(readelf(binary,'-h','-l','-d'),shared,binary.relative_to(target).as_posix())
        todo=set(direct)|set(extra)|{'ld-linux-aarch64.so.1'};seen={}
        while todo:
            need(len(todo|set(seen))<=256,'sealed closure exceeds bound')
            n=min(todo);todo.remove(n)
            if n in seen:continue
            p,h=provider(n);t=readelf(p,'-h','-l','-d');deps=parse(t,True,p.relative_to(target).as_posix())
            sons=re.findall(r'\(SONAME\).*?\[([^\]]+)\]',t)
            need(sons==[n] or (n=='ld-linux-aarch64.so.1' and not sons),'sealed SONAME mismatch '+n)
            if n=='libvulkan.so.1':export(p,'vkGetInstanceProcAddr')
            seen[n]={'path':p.relative_to(target).as_posix(),'sha256':h,'bytes':p.stat().st_size,'needed':deps}
            todo|=set(deps)-set(seen)
        return {'direct':direct,'providers':seen,'providers_sha256':digest(canon(seen))}
    records={}
    for n,(exe,guard) in ENGINES.items():
        rel=f'{PREFIX}/{n}/{exe}';p=regular(target/rel,target)
        need(stat.S_IMODE(p.stat().st_mode)==0o644 and paths.get(rel,('?',None))[0]=='-rw-r--r--' and guard in p.read_bytes(),'candidate runtime guard or inert mode missing '+n)
        # Sealed executable itself and all dependencies are RPATH-free.
        h=match(p);cl=closure(p,('libvulkan.so.1',))
        need(not any(re.fullmatch(r'lib(?:X[A-Za-z0-9_-]*|xcb(?:-[A-Za-z0-9_-]+)?|wayland-(?:client|egl))\.so(?:\.[0-9]+)*',x) for x in cl['direct']),'direct desktop dependency '+n)
        records[n]={'path':rel,'sha256':h,'bytes':p.stat().st_size,'closure':cl,'execution_admitted':False}
        print('GPU_SA_SEALED_ENGINE '+canon({'engine':n,**records[n]}).decode(),flush=True)
    # The five established SA engines share this exact sealed development root.
    # Three candidate executables are installed with existing launcher markers
    # deliberately absent; two private binaries remain non-executable.
    sections={k:v for k,v in re.findall(r'^\[([^]]+)\]\n(.*?)(?=^\[|\Z)',registry,re.M|re.S)}
    need(not set(('nds','easyrpg'))&set(sections) and
         'run = /usr/libexec/banana/run-retroarch kairo98 %ROM%' in sections.get('pc98','') and
         'run = /usr/libexec/banana/run-retroarch gpsp %ROM%' in sections.get('gba','') and
         'run = /usr/libexec/banana/run-ps1 %ROM%' in sections.get('psx',''),'unqualified menu or existing core route changed')
    extra_forbidden=('etc/banana/duolite-easyrpg-owner-qualified','etc/banana/duolite-easyrpg-package-qualified.json',
        'etc/banana/duolite-gbads-owner-qualified','usr/libexec/banana/run-gbads-lite','usr/lib/banana/gbads/lite/gba-ds',
        'usr/lib/banana/duckstation/duckstation-nogui','usr/bin/drastic','usr/lib/superdrastic','usr/share/drastic')
    need(not any(rel==p or rel.startswith(p+'/') for rel in paths for p in extra_forbidden),'unexpected runtime path')
    others={
        'bananads':('usr/bin/bananads',True),
        'easyrpg':('usr/lib/banana/duolite-easyrpg/easyrpg/easyrpg-player',True),
        'kyuhachi':('usr/lib/banana/kyuhachix/runtime-0.8.1-duolite/kyuhachi-x',True),
        'gbads':('usr/lib/banana/sa-candidates/gbads/gba-ds',False),
        'duckstation-legacy':('usr/lib/banana/sa-candidates/duckstation-legacy/duckstation-nogui',False),
    }
    for n,(rel,exe) in others.items():
        p=regular(target/rel,target);mode=stat.S_IMODE(p.stat().st_mode)
        need((bool(mode&0o111) if exe else mode==0o644 and paths.get(rel,('?',None))[0]=='-rw-r--r--'),'unexpected sealed candidate mode '+n)
        if n=='gbads':need(b'GBA DS: Duo Lite compile qualification only' in p.read_bytes(),'GBADS guard missing')
        if n=='duckstation-legacy':
            source=regular(out/'build/banana-duckstation-legacy-bfa792ddbff11c102521124f235ccb310cac6e6a/src/duckstation-nogui/nogui_host.cpp',out)
            need('volatile const bool private_install_disabled = true;' in source.read_text() and 'if (private_install_disabled) return EXIT_FAILURE;' in source.read_text(),'DuckStation actual build guard missing')
        records[n]={'path':rel,'sha256':match(p),'bytes':p.stat().st_size,'closure':closure(p),'execution_admitted':False}
        print('GPU_SA_SEALED_ENGINE '+canon({'engine':n,**records[n]}).decode(),flush=True)
    icd=regular(select_turnip_icd(target),target);raw=icd.read_bytes();need(len(raw)<4096,'oversized ICD')
    inf=json.loads(raw)['ICD'];need(inf['library_path'] in ('/usr/lib/libvulkan_freedreno.so','libvulkan_freedreno.so'),'wrong ICD driver path')
    driver_aliases=[];driver=staged_path(target,'usr/lib/libvulkan_freedreno.so',driver_aliases)
    for rel,value in driver_aliases:
        need(paths.get(rel,('?',None))[0].startswith('l') and paths[rel][1]==value,'sealed ICD library alias mismatch')
    export(driver,'vk_icdGetInstanceProcAddr')
    driver_rec={'icd':icd.relative_to(target).as_posix(),'icd_sha256':match(icd),'driver_sha256':match(driver),'closure':closure(driver,shared=True)}
    # Every explicitly installed notice must match the actual combined legal receipt.
    base=receipt.get('installed_notice_sha256s',{});extra=rights.get('additional_private_installed_notice_sha256s',{})
    need(len(base)==135 and len(extra)==14 and not set(base)&set(extra),'missing exact legal/private notice mappings')
    expected={**base,**extra}
    need(set(expected)==set(rights.get('installed_notice_paths',[])) and len(expected)==149,'incomplete installed notice mapping')
    for rel,h in expected.items():
        need(rel.startswith(('usr/share/licenses/duolite-gpu-sa/','usr/share/licenses/duo-native-candidates/','usr/share/licenses/duolite-bananads/','usr/share/licenses/duolite-easyrpg/','usr/lib/banana/kyuhachix/runtime-0.8.1-duolite/licenses/')) and match(regular(target/rel,target))==h,'sealed notice mismatch '+rel)
    result={'scope':'sealed nonbootable source-built development root only; no game, lease, driver runtime, firmware or OTA',
            'rootfs_sha256':installer['sha'](image),'engines':records,'dynamic_turnip':driver_rec,'notice_count':len(expected)}
    print('GPU_SA_SEALED_RESULT '+canon(result).decode(),flush=True)
    return result
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('usage: gpu-sa-integrated-sealed.py WORK')
    try:seal(sys.argv[1])
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as e:raise SystemExit(str(e))

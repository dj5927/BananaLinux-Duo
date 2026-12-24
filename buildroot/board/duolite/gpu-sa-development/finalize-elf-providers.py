#!/usr/bin/env python3
"""Exact seven-SA owner-clean post-finalize empty RUNPATH / libudev audit.

Buildroot 679b9ead target-finalize sanitizes libtool/CMake build RPATHs,
but the actual pinned target kept one empty DT_RUNPATH on 17 libraries.
Complete only those known empty tags; never accept nonempty or unknown
RPATH, and leave the independent packed-root seal unchanged.
"""
import hashlib,json,os,re,runpy,shutil,stat,subprocess,sys,tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
I=runpy.run_path(str(HERE/'install.py'));need=I['need'];canonical_root=I['root'];regular=I['regular'];staged_path=I['staged_path']
REQUIRED=set('''BR2_BANANA_DUOLITE BR2_aarch64 BR2_ROOTFS_DEVICE_CREATION_DYNAMIC_EUDEV BR2_PACKAGE_EUDEV BR2_PACKAGE_HAS_UDEV BR2_PACKAGE_LIBUDEV_ZERO
BR2_BANANA_DUOLITE_OWNER_CLEAN_ROOT BR2_BANANA_DUOLITE_GPU_SA_DEV_INSTALL BR2_PACKAGE_BANANA_PPSSPP_SA202 BR2_PACKAGE_BANANA_PPSSPP_SA202_VULKAN BR2_PACKAGE_BANANA_ARMSX2 BR2_PACKAGE_BANANA_ARMSX2_SDL3_VULKAN BR2_PACKAGE_BANANA_ARMSX2_SHADERC BR2_PACKAGE_BANANA_SDL3 BR2_PACKAGE_BANANA_SDL3_TTF BR2_PACKAGE_VULKAN_LOADER BR2_PACKAGE_MESA3D_ADRENO BR2_DOWNLOAD_FORCE_CHECK_HASHES
BR2_PACKAGE_BANANADS BR2_BANANA_DUOLITE_BANANADS_NATIVE_PILOT BR2_PACKAGE_DUO_EASYRPG_PLAYER BR2_PACKAGE_BANANA_KYUHACHI BR2_PACKAGE_BANANA_GBADS BR2_PACKAGE_BANANA_DUCKSTATION_LEGACY BR2_PACKAGE_BANANA_GBADS_PRIVATE_CANDIDATE_INSTALL BR2_PACKAGE_BANANA_DUCKSTATION_LEGACY_PRIVATE_CANDIDATE_INSTALL'''.split())
DENY=set('''BR2_PACKAGE_LIBRETRO_PPSSPP202 BR2_PACKAGE_FFMPEG_GPL BR2_PACKAGE_FFMPEG_NONFREE BR2_PACKAGE_LINUX_FIRMWARE BR2_PACKAGE_QCOM_ADRENO_FIRMWARE BR2_PACKAGE_ROCKNIX_EXTRA_FIRMWARE BR2_PACKAGE_BANANA_NATIVE3DS BR2_BANANA_DUOLITE_BANANADS_PACKAGE_ONLY BR2_PACKAGE_DRASTIC BR2_PACKAGE_SUPERDRASTIC BR2_PACKAGE_DUO_SUPERDRASTIC_WITNESS BR2_PACKAGE_HOST_GENIMAGE'''.split())
# Actual finalized, packed-equal closures for all seven engines and Turnip.
# No glob, prefix-wide strip, arbitrary package or real executable path.
EMPTY_RUNPATH_LIBS={
    'usr/lib/libX11.so.6.4.0':'libX11.so.6',
    'usr/lib/libfreetype.so.6.20.6':'libfreetype.so.6',
    'usr/lib/libtheoraenc.so.2.2.1':'libtheoraenc.so.2',
    'usr/lib/libvorbis.so.0.4.9':'libvorbis.so.0',
    'usr/lib/libvorbisenc.so.2.0.12':'libvorbisenc.so.2',
    'usr/lib/libvorbisfile.so.3.3.8':'libvorbisfile.so.3',
    'usr/lib/libxcb-dri3.so.0.1.0':'libxcb-dri3.so.0',
    'usr/lib/libxcb-present.so.0.0.0':'libxcb-present.so.0',
    'usr/lib/libxcb-randr.so.0.1.0':'libxcb-randr.so.0',
    'usr/lib/libxcb-shm.so.0.0.0':'libxcb-shm.so.0',
    'usr/lib/libxcb-sync.so.1.0.0':'libxcb-sync.so.1',
    'usr/lib/libxcb-xfixes.so.0.0.0':'libxcb-xfixes.so.0',
    'usr/lib/libxcb.so.1.1.0':'libxcb.so.1',
    'usr/lib/libcurl.so.4.8.0':'libcurl.so.4',
    'usr/lib/libjpeg.so.8.3.2':'libjpeg.so.8',
    'usr/lib/libnl-genl-3.so.200.26.0':'libnl-genl-3.so.200',
    'usr/lib/libwebp.so.7.2.0':'libwebp.so.7',
}
UDEV_SONAME='libudev.so.1';EUDEV='lib/libudev.so.1.6.3'
UDEV_CONSUMERS={'bin/findmnt','bin/lsblk','usr/lib/libvulkan_freedreno.so',
    'usr/lib/banana/gpu-sa-development/armsx2/armsx2-sdl','usr/bin/rmtfs','usr/bin/retroarch','usr/bin/btmon'}

def selected(text):
    enabled={l[:-2] for l in text.splitlines() if l.endswith('=y')}
    if not REQUIRED<=enabled:return False
    need(not DENY&enabled,'forbidden seven-SA feature selected')
    return True
def elf(p,*flags):
    r=subprocess.run(['/usr/bin/readelf','-W',*flags,str(p)],capture_output=True,text=True,timeout=30,check=True,env={'PATH':'/usr/bin:/bin','LC_ALL':'C'})
    need(not r.stderr,'readelf diagnostics '+p.name);return r.stdout
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def library_info(t,soname,rel):
    need(re.search(r'Class:\s+ELF64',t) and re.search(r'Machine:\s+AArch64',t) and re.search(r'Type:\s+DYN',t),'not exact AArch64 shared ELF '+rel)
    sons=re.findall(r'\(SONAME\).*?\[([^\]]+)\]',t);need(sons==[soname],'unexpected exact SONAME '+rel)
    tags=[x.strip() for x in t.splitlines() if re.search(r'\((?:RPATH|RUNPATH)\)',x)]
    need(not tags or (len(tags)==1 and re.fullmatch(r'0x[0-9a-fA-F]+\s+\(RUNPATH\)\s+Library runpath:\s*\[\]',tags[0])),'unexpected nonempty/duplicate/RPATH tag '+rel)
    return (re.findall(r'\(NEEDED\).*?\[([^\]]+)\]',t),sons,bool(tags))
def exact_lib(target,rel):
    return regular(target/rel,target)
def normalize(target,patchelf):
    # Check the entire allowlist before changing any build-output byte. A
    # compliant no-tag ELF is a no-op, never a license to normalize a path.
    verified=[]
    for rel,soname in sorted(EMPTY_RUNPATH_LIBS.items()):
        p=exact_lib(target,rel);info=library_info(elf(p,'-h','-d'),soname,rel)
        verified.append((rel,soname,p,info,digest(p),p.stat()))
    version=subprocess.check_output([str(patchelf),'--version'],text=True,timeout=10).strip()
    need(version=='patchelf 0.13.20210805.a949ff2','unexpected pinned patchelf version')
    with tempfile.TemporaryDirectory(prefix='.seven-empty-runpath-',dir=target.parent) as tmp:
        edits=[]
        for rel,soname,p,info,before,meta in verified:
            if not info[2]:continue
            copy=Path(tmp)/p.name;shutil.copy2(p,copy)
            need(digest(copy)==before,'ELF copy changed before finalization '+rel)
            symbols=elf(p,'--dyn-syms');versions=elf(p,'--version-info')
            subprocess.run([str(patchelf),'--remove-rpath',str(copy)],check=True,timeout=30)
            new=library_info(elf(copy,'-h','-d'),soname,rel)
            need(new==(info[0],info[1],False) and elf(copy,'--dyn-syms')==symbols and elf(copy,'--version-info')==versions,'unexpected ELF ABI/dynamic metadata change '+rel)
            s=copy.stat();need((stat.S_IMODE(s.st_mode),s.st_uid,s.st_gid)==(stat.S_IMODE(meta.st_mode),meta.st_uid,meta.st_gid),'ELF metadata changed '+rel)
            edits.append((p,copy,before,digest(copy),rel))
        for p,copy,before,after,rel in edits:need(digest(p)==before,'target ELF changed during finalization '+rel)
        for p,copy,before,after,rel in edits:
            os.replace(copy,p)
            print('SEVEN_EMPTY_RUNPATH_REMOVED '+json.dumps({'path':rel,'before':before,'after':after},sort_keys=True),flush=True)
    return len(edits)
def symbols(t):
    exports=set();imports=set()
    for line in t.splitlines():
        cols=line.split()
        if len(cols)<8 or not cols[0].rstrip(':').isdigit() or not cols[7].startswith('udev_'):continue
        if cols[6]=='UND':imports.add(cols[7])
        elif cols[4] in ('GLOBAL','WEAK'):exports.add(cols[7])
    return exports,imports
def satisfies(name,exported):
    if '@' in name:
        sym,ver=name.split('@',1);ver=ver.lstrip('@')
        return sym+'@'+ver in exported or sym+'@@'+ver in exported
    return name in exported or any(x.startswith(name+'@@') for x in exported)
def audit_udev(target):
    # Suppressing libudev-zero target install in this lane must leave the
    # official eudev daemon and sole real default-path libudev provider.
    e=exact_lib(target,EUDEV);need(staged_path(target,'lib/libudev.so.1')==e,'wrong exact eudev alias')
    need(not os.path.lexists(target/'usr/lib/libudev.so.1'),'duplicate libudev-zero runtime provider')
    if os.path.lexists(target/'usr/lib/libudev.so'):
        need(staged_path(target,'usr/lib/libudev.so')==e,'unexpected unversioned libudev alias')
    for d in ('lib','usr/lib','lib64','usr/lib64'):
        try:p=staged_path(target,d+'/'+UDEV_SONAME)
        except FileNotFoundError:continue
        need(p==e,'ambiguous default-path libudev provider')
    need(not library_info(elf(e,'-h','-d'),UDEV_SONAME,EUDEV)[2],'eudev provider RPATH not empty-free')
    for rel in ('sbin/udevd','sbin/udevadm','etc/init.d/S10udevd'):
        p=staged_path(target,rel);need(bool(p.stat().st_mode&0o111),'missing exact eudev runtime file '+rel)
    exports,_=symbols(elf(e,'--dyn-syms'));need(exports,'missing eudev exports')
    checked=0;consumers={}
    for base,dirs,files in os.walk(target,followlinks=False):
        for name in files:
            p=Path(base)/name
            if p.is_symlink() or not p.is_file():continue
            with p.open('rb') as f:magic=f.read(4)
            if magic!=b'\x7fELF':continue
            checked+=1;need(checked<=4096,'unexpected seven-SA ELF inventory size')
            t=elf(p,'-d')
            if not re.search(r'\(NEEDED\).*?\[libudev\.so\.1\]',t):continue
            rel=p.relative_to(target).as_posix();need(rel in UDEV_CONSUMERS,'unexpected libudev consumer '+rel)
            _,imports=symbols(elf(p,'--dyn-syms'));need(imports and all(satisfies(n,exports) for n in imports),'eudev does not provide actual versioned/default ABI '+rel)
            consumers[rel]=sorted(imports)
    need(set(consumers)==UDEV_CONSUMERS,'unexpected actual seven-SA libudev consumer inventory')
    print('SEVEN_EUDEV_SOLE_PROVIDER '+json.dumps({'path':EUDEV,'sha256':digest(e),'consumers':consumers},sort_keys=True),flush=True)
    return consumers
def main():
    need(len(sys.argv)==5,'usage: finalize-elf-providers.py TARGET BASE CONFIG PATCHELF')
    target,base,config,patchelf=map(Path,sys.argv[1:]);base=canonical_root(base)
    need(config==base/'.config' and config.is_file() and not config.is_symlink(),'wrong actual resolved build config')
    if not selected(config.read_text()):return
    target=canonical_root(target);need(target==base/'target' and patchelf==base/'host/bin/patchelf','outside exact build output')
    patchelf=regular(patchelf,base);need(bool(patchelf.stat().st_mode&0o111),'nonexecutable host patchelf')
    # Check runtime provider before modifying any exact allowlisted library.
    audit_udev(target);n=normalize(target,patchelf)
    print('Seven-SA exact ELF finalization: '+str(n)+' empty RUNPATH tags removed; sole eudev ABI checked; original seal still required.')
if __name__=='__main__':
    try:main()
    except (OSError,ValueError,subprocess.SubprocessError) as e:sys.exit(str(e))

#!/usr/bin/env python3
"""Private PPSSPP package-only proof. Never writes activation markers."""
import argparse, hashlib, json, os, re, shutil, stat, subprocess, tarfile
from pathlib import Path, PurePosixPath
C=json.loads(Path(__file__).with_name('ppsspp202-source-contract.json').read_text())
def require(cond,msg):
    if not cond: raise ValueError(msg)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(args,**kwargs):
    return subprocess.check_output([str(x) for x in args],text=True,stderr=subprocess.STDOUT,**kwargs)
def vars(e):
    return dict(line.split('=',1) for line in (e/'sources-vars.txt').read_text().splitlines())
def archive_matches_checkout(archive,checkout,prefix):
    """Buildroot git4 emits all non-directory entries except the root .git.
    Read without extraction; verify each regular file and symlink, no extras.
    Git status below establishes a clean exact checkout before this comparison.
    """
    expected={}
    for base,dirs,files in os.walk(checkout,followlinks=False):
        if Path(base)==checkout:
            dirs.remove('.git')
        for name in dirs[:]:
            path=Path(base)/name
            if path.is_symlink():
                files.append(name);dirs.remove(name)
        for name in files:
            path=Path(base)/name
            expected[path.relative_to(checkout).as_posix()]=path
    seen=set()
    with tarfile.open(archive,'r|gz') as t:
        for m in t:
            parts=PurePosixPath(m.name).parts
            require(len(parts)>1 and parts[0]==prefix and '..' not in parts,
                    'archive path outside exact source prefix')
            rel='/'.join(parts[1:])
            require(rel in expected and rel not in seen,'unexpected/duplicate archive member '+rel)
            path=expected[rel];seen.add(rel)
            st=path.lstat()
            if m.isfile():
                require(stat.S_ISREG(st.st_mode) and m.size==st.st_size,'archive file type/size '+rel)
                with t.extractfile(m) as f:
                    require(hashlib.file_digest(f,'sha256').hexdigest()==sha(path),'archive content differs '+rel)
            elif m.issym():
                require(stat.S_ISLNK(st.st_mode) and os.readlink(path)==m.linkname,'archive symlink differs '+rel)
                require(not PurePosixPath(m.linkname).is_absolute() and
                        (path.parent/m.linkname).resolve().is_relative_to(checkout),'archive symlink escapes '+rel)
            else:
                raise ValueError('unexpected archive member type '+rel)
    require(seen==set(expected),'archive missing checkout files')
    return len(seen)

def source(e,b):
    v=vars(e);d=Path(v['LIBRETRO_PPSSPP202_DL_DIR']).resolve(strict=True);g=d/'git'
    def git(*args):return run(['git','-C',g,*args]).strip()
    require(git('rev-parse','HEAD')==C['commit'] and git('rev-parse','HEAD^{tree}')==C['tree'],'source checkout identity')
    require(git('rev-parse','refs/tags/v2.0.2')==C['tag_object'] and git('rev-parse','refs/tags/v2.0.2^{}')==C['commit'],'release tag identity')
    top={}
    for line in git('ls-tree','-r','HEAD').splitlines():
        meta,p=line.split('\t',1);mode,typ,obj=meta.split()
        if mode=='160000':top[p]=obj
    require(top==C['gitlinks'],'top-level gitlink manifest')
    sub=run(['git','-C',g,'submodule','status','--recursive'])
    actual={}
    for line in sub.splitlines():
        require(line.startswith(' '),'submodule not exactly checked out: '+line)
        obj,p,*_=line[1:].split()
        require(re.fullmatch('[0-9a-f]{40}',obj) and p not in actual,'bad submodule receipt')
        actual[p]=obj
    require(actual=={**top,**C['nested_gitlinks']},'recursive source checkout mismatch')
    for p in ('',*actual):
        work=g/p
        require(not run(['git','-C',work,'status','--porcelain','--untracked-files=all','--ignore-submodules=all']).strip(),
                'dirty or untracked git checkout '+p)
    for p,h in C['files_sha256'].items():require(sha(g/p)==h,'source file mismatch '+p)
    require(sha(g/'libretro/libretro-common/include/libretro.h')==C['libretro_header_sha256'],'libretro submodule header mismatch')
    archive=d/v['LIBRETRO_PPSSPP202_SOURCE']
    require(archive.name==f'libretro-ppsspp202-{C["commit"]}-git4.tar.gz','wrong export name')
    require(archive.is_file() and not archive.is_symlink(),'missing source archive')
    require(archive.stat().st_size==C['archive_bytes'] and sha(archive)==C['archive_sha256'],'unqualified git4 archive')
    count=archive_matches_checkout(archive,g,f'libretro-ppsspp202-{C["commit"]}')
    require(count==C['archive_entries'],'exact git4 archive entry count')
    (e/'gitlinks.txt').write_text(sub)
    (e/'source.json').write_text(json.dumps({'commit':C['commit'],'tree':C['tree'],'tag_object':C['tag_object'],'gitlinks':actual,'archive_sha256':sha(archive),'archive_bytes':archive.stat().st_size,'archive_entries_verified':count,'notice_sha256':C['files_sha256']['LICENSE.TXT'],'redistribution_qualified':False},indent=2)+'\n')
def runtime(e,b,qemu):
    root=(b/'target').resolve(strict=True); src=b/'build'/('libretro-ppsspp202-'+C['commit'])
    v=vars(e)
    source_receipt=json.loads((e/'source.json').read_text())
    require(source_receipt['archive_sha256']==C['archive_sha256'] and
            sha(Path(v['LIBRETRO_PPSSPP202_DL_DIR'])/v['LIBRETRO_PPSSPP202_SOURCE'])==C['archive_sha256'],
            'source archive changed after qualification')
    require(sha(Path(v['FFMPEG_DL_DIR'])/v['FFMPEG_SOURCE'])==C['ffmpeg_sha256'],'FFmpeg source archive mismatch')
    require(v['FFMPEG_SOURCE']=='ffmpeg-6.1.5.tar.xz','FFmpeg version')
    require(sha(src/'LICENSE.TXT')==C['files_sha256']['LICENSE.TXT'],'extracted license')
    require(sha(src/'libretro/libretro-common/include/libretro.h')==C['libretro_header_sha256'],'extracted libretro ABI header')
    require(sha(src/'libretro/libretro.cpp')==C['files_sha256']['libretro/libretro.cpp'],'unmodified libretro source')
    cmake=(src/'buildroot-build/CMakeCache.txt').read_text()
    for key,value in {'LIBRETRO':'ON','VULKAN':'OFF','USING_GLES2':'ON','USE_SYSTEM_FFMPEG':'ON','USE_FFMPEG':'ON'}.items():
        require(re.search(r'^'+key+r':[^=]+='+value+r'$',cmake,re.M),'CMake flag mismatch '+key)
    require('BUILD_BUNDLED_FFMPEG:BOOL=ON' not in cmake,'bundled FFmpeg')
    for p in ('etc/banana/ppsspp-owner-qualified','etc/banana/update-enabled','lib/firmware','usr/lib/firmware'):
        require(not (root/p).exists() and not (root/p).is_symlink(),'unexpected activation/firmware '+p)
    core=root/'usr/lib/libretro/ppsspp_libretro.so'
    def safe(p):
        require(p.is_file() and p.resolve().is_relative_to(root),'target file escaped '+str(p));return p.resolve()
    safe(core)
    notice=safe(root/'usr/share/banana/ppsspp-2.0.2/LICENSE.TXT')
    require(sha(notice)==C['files_sha256']['LICENSE.TXT'],'installed GPL notice')
    compat=safe(root/'usr/share/banana/ppsspp-2.0.2/compat.ini')
    require(sha(compat)==sha(src/'assets/compat.ini'),'compat.ini mismatch')
    elf=run(['readelf','-W','-h','-d',core])
    require('AArch64' in elf and 'ELF64' in elf and 'DYN (Shared object file)' in elf and not re.search(r'\((?:RPATH|RUNPATH)\)',elf),'wrong target DSO')
    for soname in ('libavcodec.so.60','libavformat.so.60','libavutil.so.58','libswscale.so.7'):
        require(soname in elf,'missing system FFmpeg link '+soname)
    (e/'elf.txt').write_text(elf)
    for p in ('home','system/PPSSPP','save','runtime'):(e/p).mkdir(parents=True,exist_ok=False)
    shutil.copyfile(compat,e/'system/PPSSPP/compat.ini')
    env={'PATH':os.defpath,'LC_ALL':'C','HOME':str(e/'home'),'XDG_RUNTIME_DIR':str(e/'runtime')}
    loader=safe(root/'lib/ld-linux-aarch64.so.1')
    command=[qemu,'-cpu','cortex-a72','-L',root,loader,'--inhibit-cache','--library-path',f'{root}/lib:{root}/usr/lib']
    listed=run(command+['--list',core],env=env,cwd=e,timeout=60)
    # Retain actual loader output even on a confinement refusal.
    (e/'loader.txt').write_text(listed)
    require('not found' not in listed,'target loader not complete')
    for p in re.findall(r'=>\s+(/[^\s]+)',listed):require(Path(p).resolve().is_relative_to(root),'host library '+p)
    probe=run(command+[e/'probe',core,e/'system',e/'save'],env=env,cwd=e,timeout=120)
    require('PASS PPSSPP v2.0.2-facf1f4 ABI=1' in probe and 'no-ROM/no-context init/deinit' in probe,'no-ROM probe failed')
    (e/'rom-free.txt').write_text(probe)
    # Only inventory license/notice names + hashes. This is not a grant assessment.
    notices={}
    for p in src.rglob('*'):
        if p.is_file() and not p.is_symlink() and re.match(r'(?i)^(license|copying|notice|copyright)([._-].*)?$',p.name):
            notices[str(p.relative_to(src))]=sha(p)
    (e/'notice-inventory.json').write_text(json.dumps(notices,sort_keys=True,indent=2)+'\n')
    require(not (b/'images').exists() or not any((b/'images').iterdir()),'image unexpectedly created')
    (e/'package-only.json').write_text(json.dumps({'format':'duolite-ppsspp202-package-only-v1','core_sha256':sha(core),'core_bytes':core.stat().st_size,'ffmpeg_sha256':C['ffmpeg_sha256'],'compat_sha256':sha(compat),'rom_free_init_deinit':True,'hardware_context_proven':False,'physical_owner_proven':False,'redistribution_qualified':False,'activation':False},indent=2)+'\n')
    print('PASS ARM64 libretro package and no-ROM startup, no graphics context or admission.')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['source','runtime']);p.add_argument('evidence',type=Path);p.add_argument('build',type=Path);p.add_argument('--qemu')
    a=p.parse_args();e=a.evidence.resolve(strict=True);b=a.build.resolve(strict=True)
    if a.mode=='source':source(e,b)
    else:
        require(a.qemu and (e/'source.json').is_file(),'missing prior source proof/QEMU')
        runtime(e,b,a.qemu)

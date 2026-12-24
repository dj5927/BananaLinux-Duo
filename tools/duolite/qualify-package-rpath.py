import hashlib,re,struct,subprocess,sys
from pathlib import Path
b,e,sysroot=map(Path,sys.argv[1:4]);root=(b/'target').resolve()
providers=tuple(sys.argv[4:])
if providers not in (('libfreetype.so.6',),('libbz2.so.1.0','libXau.so.6','libXdmcp.so.6','libfreetype.so.6')):
    raise ValueError('unwitnessed package provider scope')
host=b/'host/bin/patchelf'
expected=(sysroot/'usr/lib').resolve(strict=True)
log=[]
def identity(p):
    with p.open('rb') as f:
        h=f.read(20)
        if len(h)!=20 or h[:6]!=b"\x7fELF\x02\x01" or struct.unpack("<HH",h[16:20])!=(3,183):
            raise ValueError("not an AArch64 shared library: "+str(p))
        f.seek(0)
        return hashlib.file_digest(f,'sha256').hexdigest()
def dyn(p):
    return subprocess.check_output(['readelf','-W','-d',str(p)],text=True)
def needed(text):
    return re.findall(r'\((?:NEEDED|SONAME)\).*?\[([^\]]+)\]',text)
try:
    # run 51486364451, build.log:20394: libtool links libfreetype.so.6
    # with the *exact* Buildroot staging usr/lib RPATH. This pulls libbz2
    # out of target via that provider, even though the app has no RPATH.
    for soname in providers:
        p=root/'usr/lib'/soname
        if not p.exists():
            if soname=='libfreetype.so.6':raise ValueError("missing witnessed direct provider: "+soname)
            continue
        p=p.resolve(strict=True)
        if not p.is_relative_to(root) or not p.is_file():raise ValueError("unsafe target provider")
        before_hash=identity(p)
        before=dyn(p)
        log.extend([soname,str(p),"before_sha256="+before_hash,before])
        paths=re.findall(r'\((?:RPATH|RUNPATH)\).*?\[([^\]]*)\]',before)
        if paths:
            # Accept repeated identical linker arguments only; no other path,
            # $ORIGIN, empty token or host directory is ever removed.
            if len(paths)!=1 or any(x!=str(expected) for x in paths[0].split(':')):
                raise ValueError("unexpected provider RPATH: "+soname)
            subprocess.run([host,'--remove-rpath',p],check=True)
        after_hash=identity(p)
        after=dyn(p)
        log.extend(["after_sha256="+after_hash,after])
        if re.search(r'\((?:RPATH|RUNPATH)\)',after) or needed(before)!=needed(after):
            raise ValueError("provider RPATH removal or dependency identity failed: "+soname)
finally:
    (e/'provider-rpath.txt').write_text('\n'.join(log)+'\n')

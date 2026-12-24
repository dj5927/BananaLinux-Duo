#!/usr/bin/env python3
"""Inspect/fix exact staging-only paths in PPSSPP's private target closure.

This is not target-finalize and never uses or copies SDK libraries to target.
Preflight the entire DT_NEEDED closure before editing any target DSO; refuse
foreign/relative RPATH and any dependency that cannot be found in target.
"""
import hashlib
import re
import struct
import subprocess
import sys
from pathlib import Path

def require(ok,msg):
    if not ok:
        raise ValueError(msg)

def identity(path):
    with path.open('rb') as handle:
        h=handle.read(20)
        require(len(h)==20 and h[:6]==b"\x7fELF\x02\x01" and
                struct.unpack("<HH",h[16:20])==(3,183),
                'not an AArch64 DSO: '+str(path))
        handle.seek(0)
        return hashlib.file_digest(handle,'sha256').hexdigest()

def tags(dyn,pattern):
    return re.findall(r'\((?:'+pattern+r')\).*?\[([^\]]*)\]',dyn)

def readelf(path):
    return subprocess.check_output(['readelf','-W','-d',str(path)],text=True)

def strip_path(patchelf,path):
    subprocess.run([str(patchelf),'--remove-rpath',str(path)],check=True)

def inspect_and_fix(root,expected,patchelf,log,*,read=readelf,strip=strip_path):
    root=root.resolve(strict=True)
    expected=expected.resolve(strict=True)
    def safe(path):
        resolved=path.resolve(strict=True)
        require(resolved.is_relative_to(root) and resolved.is_file(),
                'unsafe target DSO '+str(path))
        return resolved
    def provider(name):
        require(re.fullmatch(r'[A-Za-z0-9_.+-]+',name) and name not in ('.','..'),
                'non-SONAME DT_NEEDED '+name)
        hits=[]
        for d in ('lib','usr/lib'):
            q=root/d/name
            if q.exists() or q.is_symlink():
                hits.append(safe(q))
        require(hits and len(set(hits))==1,'missing/ambiguous target SONAME '+name)
        return hits[0]
    core=safe(root/'usr/lib/libretro/ppsspp_libretro.so')
    inspected={}
    pending=[('ppsspp_libretro.so',core)]
    while pending:
        name,path=pending.pop()
        if path in inspected:
            require(tags(inspected[path][1],'SONAME') in ([],[name]),
                    'SONAME alias mismatch '+name)
            continue
        hash_before=identity(path)
        dyn=read(path)
        deps=tags(dyn,'NEEDED')
        names=tags(dyn,'SONAME')
        require(names in ([],[name]),'target SONAME mismatch '+name)
        paths=tags(dyn,'RPATH|RUNPATH')
        log.extend([name,str(path),'before_sha256='+hash_before,dyn])
        if paths:
            require(path!=core and len(paths)==1 and
                    re.fullmatch(re.escape(str(expected))+r'(?::'+re.escape(str(expected))+r')*',paths[0]),
                    'unexpected RPATH: '+name)
        inspected[path]=(hash_before,dyn,bool(paths))
        pending.extend((dep,provider(dep)) for dep in deps)
    # Stage-only RPATH may enter through xcb/X11 or another transitive provider,
    # even when the PPSSPP core has none. Every candidate is already confined.
    for path,(hash_before,before,fix) in inspected.items():
        require(identity(path)==hash_before,'target DSO changed during inspection '+str(path))
        if fix:
            strip(patchelf,path)
        after_hash=identity(path)
        after=read(path)
        require(not tags(after,'RPATH|RUNPATH') and tags(after,'NEEDED')==tags(before,'NEEDED') and
                tags(after,'SONAME')==tags(before,'SONAME'),
                'provider path or dependency identity failed '+str(path))
        require(fix or after_hash==hash_before,'unmodified target DSO changed '+str(path))
        log.extend(['after='+str(path),'after_sha256='+after_hash,after])
    return len(inspected)

def main():
    if len(sys.argv)!=4:
        raise SystemExit('usage: qualify-ppsspp202-rpath.py BUILD EVIDENCE SYSROOT')
    b,e,sysroot=(Path(v).resolve(strict=True) for v in sys.argv[1:])
    root=(b/'target').resolve(strict=True)
    host=(b/'host').resolve(strict=True)
    expected=(sysroot/'usr/lib').resolve(strict=True)
    require(root==b/'target' and host==b/'host' and expected.is_relative_to(host),
            'unsafe private build/staging directory')
    patchelf=(host/'bin/patchelf').resolve(strict=True)
    require(patchelf.is_relative_to(host) and patchelf.is_file(),'unsafe host patchelf')
    log=[]
    try:
        count=inspect_and_fix(root,expected,patchelf,log)
        print('PASS PPSSPP private target DT_NEEDED closure providers:',count)
    finally:
        (e/'provider-rpath.txt').write_text('\n'.join(log)+'\n')
if __name__=='__main__':
    main()

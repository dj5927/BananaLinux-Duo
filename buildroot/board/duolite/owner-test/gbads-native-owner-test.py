#!/usr/bin/python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Private owner-test admission. Never reads/copies canonical SRAM or state."""
import os, stat, sys
from pathlib import Path

ROOT_REL=Path("banana/owner-sa-test/gbads")
VALID_RAW={512,8192,32768,65536,131072}
ROM_EXT={".gba",".zip",".7z"}
def require(test,reason):
    if not test: raise ValueError(reason)
def immutable(p,exact=None,executable=False):
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        s=os.fstat(fd)
        require(stat.S_ISREG(s.st_mode) and s.st_uid==0 and not s.st_mode&0o22 and
                os.fstatvfs(fd).f_flag&os.ST_RDONLY, "Nonimmutable owner-test file")
        if exact is not None: require(s.st_size==len(exact) and os.read(fd,len(exact)+1)==exact,"Wrong owner-test identity")
        if executable: require(s.st_mode&0o111,"Missing native executable mode")
    finally: os.close(fd)
def absent(p):
    try: p.lstat();return False
    except FileNotFoundError:return True
def gate():
    root=Path("/etc/banana")
    immutable(root/"board",b"duolite\n")
    immutable(root/"owner-local-test-only",b"duolite-owner-local-sd-test-not-ota-v1.0\n")
    immutable(root/"duolite-gbads-owner-test",b"duolite-gbads-owner-test-v1\n")
    require(absent(root/"update-enabled") and absent(root/"duolite-gbads-owner-qualified"),"Wrong release/qualified gate")
def safe(p,kind):
    s=p.lstat()
    require(kind(s.st_mode),"Unsafe test path: "+str(p))
    if stat.S_ISREG(s.st_mode):require(s.st_nlink==1,"Aliased private file")
    return s
def parents(p):
    for x in reversed(p.parents): safe(x,stat.S_ISDIR)
def mkdir(p):
    if absent(p):p.mkdir(mode=0o700)
    safe(p,stat.S_ISDIR)
def admit(data,rom,requested,create):
    shelf=data/"roms/gba";root=data/ROOT_REL
    require(data.is_absolute() and rom.is_absolute() and requested.is_absolute() and
            ".." not in rom.parts+requested.parts and rom.is_relative_to(shelf) and rom.suffix.casefold()==".gba" and
            rom.stem and not rom.stem.startswith(".") and len(os.fsencode(rom.stem+".srm"))<256 and
            len(os.fsencode(str(rom)))<1000 and not any(c in str(rom) for c in "\r\n"),"Unqualified GBA ROM")
    parents(rom);safe(rom,stat.S_ISREG)
    matches=[];n=0
    for directory,dirs,files in os.walk(shelf,followlinks=False):
        for d in dirs:safe(Path(directory)/d,stat.S_ISDIR)
        for f in files:
            n+=1;require(n<=65536,"GBA shelf exceeds identity bound")
            p=Path(directory)/f
            if p.stem.casefold()==rom.stem.casefold() and p.suffix.casefold() in ROM_EXT:
                safe(p,stat.S_ISREG);matches.append(p)
    require(matches==[rom],"Ambiguous GBA ROM basename")
    require(requested==root/"saves"/(rom.stem+".srm"),"Not isolated test SRAM")
    parents(data);safe(data,stat.S_ISDIR)
    for p in (data/"banana",data/"banana/owner-sa-test",root,root/"saves",root/"states",root/"patches",root/"screenshots"):
        if create:mkdir(p)
        else:safe(p,stat.S_ISDIR)
    count=0
    for directory,dirs,files in os.walk(root,followlinks=False):
        for d in dirs:safe(Path(directory)/d,stat.S_ISDIR)
        for f in files:
            count+=1;require(count<=65536,"Private test namespace exceeds bound")
            safe(Path(directory)/f,stat.S_ISREG)
    for p in (root/"saves").iterdir():
        require(p.name not in (".gbads-next.tmp",".gbads-recovery.raw",".gbads-recovery.meta"),"Preserve unresolved private save transaction")
        if p.stem.casefold()==rom.stem.casefold():
            require(p==requested and p.lstat().st_size in VALID_RAW,"Conflicting or invalid private SRAM")
    return requested
if __name__=="__main__":
    try:
        require(len(sys.argv)==3,"Expected ROM and private SRAM")
        gate();admit(Path("/data"),Path(sys.argv[1]),Path(sys.argv[2]),False)
    except (OSError,ValueError) as e:
        print("GBADS owner-test admission refused:",e,file=sys.stderr);sys.exit(2)

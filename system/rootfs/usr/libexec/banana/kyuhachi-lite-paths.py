#!/usr/bin/python3
"""Dormant native Kyuhachi direct path contract. Not a launch authorization."""
from pathlib import Path
import hashlib
import os
import stat
import sys
EXT={'.hdm','.hdi','.fdi','.nhd','.nfd','.d88','.d77','.88d','.98d','.img','.ima','.xdf','.dsk','.hdd'}

def path_kind(path,kind):
    for parent in reversed(path.parents):
        if not stat.S_ISDIR(parent.lstat().st_mode):
            raise ValueError("unsafe directory: "+str(parent))
    if not kind(path.lstat().st_mode):raise ValueError("unsafe path: "+str(path))

def mkdir(path):
    for p in [*reversed(path.parents),path]:
        if not p.exists() and not p.is_symlink():p.mkdir()
        if not stat.S_ISDIR(p.lstat().st_mode):raise ValueError("unsafe path: "+str(p))

def prepare(data,rom):
    if not rom.is_absolute() or ".." in rom.parts or not rom.is_relative_to(data/"roms/pc98") or rom.suffix.lower() not in EXT:
        raise ValueError("native Kyuhachi requires an explicit local PC-98 image")
    path_kind(rom,stat.S_ISREG)
    if not rom.stat().st_size:raise ValueError("empty PC-98 image")
    uid=hashlib.sha256(os.fsencode(rom)).hexdigest()
    legacy=data/"banana/kyuhachix/games"/uid/"saves"
    if legacy.is_symlink() or legacy.exists():
        path_kind(legacy,stat.S_ISDIR)
        if any(legacy.iterdir()):
            raise ValueError("old Kyuhachi save directory exists; preserved, not imported")
    states=data/"states/pc98/kyuhachi"/uid
    if states.is_symlink() or states.exists():
        path_kind(states,stat.S_ISDIR)
        count=0
        for directory,dirs,files in os.walk(states,followlinks=False):
            count+=len(dirs)+len(files)
            if count>4096:raise ValueError("old Kyuhachi state tree needs review")
            for d in dirs:
                p=Path(directory)/d;path_kind(p,stat.S_ISDIR)
                if d=="disk" and any(p.iterdir()):
                    raise ValueError("old working disk in state tree; preserved, not imported")
            for f in files:path_kind(Path(directory)/f,stat.S_ISREG)
    mkdir(data/"saves");mkdir(states)
    # Native working copy is created by the guarded C++ source only.
    return uid,str(states),str(data/"saves")

if __name__=="__main__":
    try:
        if Path("/etc/banana/board").read_text().strip()!="duolite":raise ValueError("Duo Lite only")
        if len(sys.argv)!=2:raise ValueError("one local ROM required")
        for value in prepare(Path("/data"),Path(sys.argv[1])):print(value)
    except (OSError,ValueError) as e:
        print("Kyuhachi paths: "+str(e),file=sys.stderr);sys.exit(69)

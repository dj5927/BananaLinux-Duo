#!/usr/bin/env python3
"""Dormant native per-ROM save admission. No copying, migration or launch."""
import argparse
import os
from pathlib import Path
import stat
import sys

RAW_SIZES={512,8192,32768,65536,131072}
ROM_EXT={".gba",".zip",".7z"}
LEGACY_EXT={".srm",".sav",".rtc",".flash"}
class Refused(OSError):pass
def require(ok,msg):
    if not ok:raise Refused(msg)
def mode(p):
    try:return p.lstat().st_mode
    except FileNotFoundError:return 0
def safe(path,kind,absent=False):
    for p in reversed(path.parents):require(stat.S_ISDIR(mode(p)),f"Unsafe path component: {p}")
    m=mode(path)
    if not m and absent:return False
    require(kind(m),f"Unsafe file type: {path}")
    return True
def mkdir_safe(path):
    if safe(path,stat.S_ISDIR,True):return
    path.mkdir(mode=0o755)
    safe(path,stat.S_ISDIR)
def check(data,rom,requested,create_state=False):
    require(data.is_absolute() and rom.is_absolute() and requested.is_absolute() and
            ".." not in data.parts+rom.parts+requested.parts,"Noncanonical path")
    shelf=data/"roms/gba"
    # Initial qualification only uncompressed GBA; archive-member and
    # GB/GBC identity not verified. Native maps depend on original ROM.
    require(rom.is_relative_to(shelf) and rom.suffix.casefold()==".gba" and
            rom.stem and not rom.stem.startswith(".") and
            len(os.fsencode(rom.stem+".srm"))<256 and
            not any(c in rom.name for c in "\r\n"),"Unqualified ROM name/location")
    safe(rom,stat.S_ISREG)
    seen=0;matches=[]
    for directory,dirs,files in os.walk(shelf,followlinks=False):
        for name in dirs:safe(Path(directory)/name,stat.S_ISDIR)
        for name in files:
            seen+=1;require(seen<=65536,"GBA shelf exceeds identity bound")
            p=Path(directory)/name
            if p.stem.casefold()==rom.stem.casefold() and p.suffix.casefold() in ROM_EXT:
                safe(p,stat.S_ISREG);matches.append(p)
    require(matches==[rom],"Ambiguous GBA title basename/case/archive")
    root=data/"saves";safe(root,stat.S_ISDIR)
    group=root/"gba";group_present=safe(group,stat.S_ISDIR,True)
    canonical=group/(rom.stem+".srm")
    require(requested==canonical,"Native save path differs from canonical GBA SRAM")
    aliases=[]
    for p in group.iterdir() if group_present else ():
        if p.name.casefold() in {".gbads-recovery.meta",".gbads-recovery.raw",".gbads-next.tmp"}:
            raise Refused("Unresolved native save transaction; preserve recovery files")
        if p.stem.casefold()==rom.stem.casefold() and p.suffix.casefold() in LEGACY_EXT:
            safe(p,stat.S_ISREG);aliases.append(p)
    require(all(p==canonical for p in aliases) and len(aliases)<=1,"Conflicting canonical/alternate native save")
    if aliases:
        st=canonical.lstat()
        require(st.st_size in RAW_SIZES and st.st_nlink==1,"Unsupported save size or alias")
    # Refuse relevant legacy even if canonical also exists. Never choose
    # by timestamp or move/copy a file. Includes Stock GBADS paths.
    legacy=(root,rom.parent,root/"gpSP",root/"mGBA",root/"VBA Next",
            root/"VBA-M",root/"Meteor",data/"store/apps/gbads/saves",
            data/"roms/ports/gba-ds/saves")
    for folder in dict.fromkeys(legacy):
        present=True
        for component in (*reversed(folder.parents),folder):
            m=mode(component)
            if not m:
                present=False;break
            require(stat.S_ISDIR(m),f"Unsafe legacy directory: {component}")
        if not present:continue
        for p in folder.iterdir():
            if p.stem.casefold()==rom.stem.casefold() and p.suffix.casefold() in LEGACY_EXT:
                raise Refused("Relevant legacy GBA save exists; no native import/overwrite")
    states=data/"states"
    if create_state:
        if not group_present:mkdir_safe(group)
        for p in (states,states/"gba",states/"gba/gbads",states/"gba/gbads/native"):mkdir_safe(p)
    return canonical

def main():
    p=argparse.ArgumentParser()
    p.add_argument("rom",type=Path);p.add_argument("canonical",type=Path)
    a=p.parse_args()
    try:
        require(Path("/etc/banana/board").read_text().strip()=="duolite","Wrong native board")
        check(Path("/data"),a.rom,a.canonical,True)
    except (OSError,ValueError) as e:
        print("GBADS native save refused:",e,file=sys.stderr);return 2
    return 0
if __name__=="__main__":sys.exit(main())

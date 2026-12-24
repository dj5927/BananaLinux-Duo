#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Private Flycast2021 console VMU/flash profile; never migrate another engine."""
from pathlib import Path
import argparse
import os
import re
import stat
import sys

EXT={".chd",".gdi",".cdi",".cue",".m3u"}
CARD=re.compile(r"(?:vmu_save_[A-D][12]\.bin|.+\.[A-D][12]\.bin)",re.IGNORECASE)
SETTING=re.compile(r'^\s*([a-zA-Z0-9_]+)\s*=\s*"?(.*?)"?\s*$')
LIMIT=128*1024

def directory(path,create=False):
    for parent in (*reversed(path.parents),path):
        try: st=parent.lstat()
        except FileNotFoundError:
            if not create: raise
            parent.mkdir()
            st=parent.lstat()
        if not stat.S_ISDIR(st.st_mode):
            raise ValueError("unsafe directory: "+str(parent))

def regular(path,optional=False):
    directory(path.parent)
    try: st=path.lstat()
    except FileNotFoundError:
        if optional:return None
        raise
    if not stat.S_ISREG(st.st_mode):
        raise ValueError("unsafe file: "+str(path))
    return st

def config(path,expected):
    if not regular(path,optional=True):return
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),"r",encoding="utf-8") as f:
        text=f.read(1024*1024+1)
    if len(text)>1024*1024 or re.search(r"(?m)^\s*#include\b",text):
        raise ValueError("unqualified override include or size "+str(path))
    seen=set()
    for line in text.splitlines():
        row=SETTING.fullmatch(line)
        if row and row[1] in expected:
            if row[1] in seen or row[2]!=expected[row[1]]:
                raise ValueError("conflicting Dreamcast save/BIOS setting "+str(path)+" "+row[1])
            seen.add(row[1])

def qualify(root,rom,overrides=()):
    roms=root/"roms/dreamcast"
    directory(roms)
    regular(rom)
    if not rom.is_relative_to(roms) or ".." in rom.parts or rom.suffix.lower() not in EXT or not rom.stem:
        raise ValueError("Dreamcast pilot requires a supported file in its canonical ROM shelf")
    # Per-content VMUs are basename-keyed by the actual core. Reject ambiguous
    # same-name content paths before any private directory creation.
    found=[]; count=0
    for folder,dirs,files in os.walk(roms,followlinks=False):
        for name in dirs: directory(Path(folder)/name)
        for name in files:
            count+=1
            if count>100000:raise ValueError("Dreamcast ROM shelf exceeds safe comparison limit")
            item=Path(folder)/name
            if item.suffix.lower() in EXT and item.stem.casefold()==rom.stem.casefold():
                regular(item);found.append(item)
    if found!=[rom]:raise ValueError("Ambiguous Dreamcast basename; preserve VMU ownership")
    bios=root/"bios"
    directory(bios)
    private=root/"saves/dreamcast/flycast2021"
    states=root/"states/dreamcast/flycast2021/retroarch"
    expected={"system_directory":str(bios),"savefile_directory":str(private),
      "savestate_directory":str(states),"sort_savefiles_enable":"false",
      "sort_savefiles_by_content_enable":"false","savefiles_in_content_dir":"false",
      "sort_savestates_enable":"false","sort_savestates_by_content_enable":"false",
      "savestates_in_content_dir":"false","block_sram_overwrite":"true"}
    # Global save/state values are intentionally scoped by run-retroarch.
    config(root/"retroarch/retroarch.cfg",{"system_directory":str(bios)})
    pending=[root/"retroarch/config/Flycast",*(Path(x) for x in overrides if x)]
    inspected=0
    while pending:
        item=pending.pop()
        try: st=item.lstat()
        except FileNotFoundError:continue
        inspected+=1
        if inspected>4096:raise ValueError("too many Dreamcast profile overrides")
        if stat.S_ISDIR(st.st_mode):
            directory(item);pending.extend(item.iterdir())
        else:
            regular(item)
            if item.suffix==".cfg":config(item,expected)
    # Legacy VMUs may be valid but engine provenance is not established.
    # Do not manufacture an empty card or silently import/overwrite by name.
    for legacy in (bios/"dc",root/"saves",root/"saves/dreamcast"):
        try: legacy.lstat()
        except FileNotFoundError:continue
        directory(legacy)
        if any(CARD.fullmatch(f.name) for f in legacy.iterdir()):
            raise ValueError("Legacy Dreamcast VMU exists; verify engine and card before importing")
    if private.exists() or private.is_symlink():
        directory(private)
        for f in private.iterdir():
            if CARD.fullmatch(f.name) or f.name in ("dc_nvmem.bin","hkt_nvmem.bin"):
                st=regular(f)
                if st.st_size!=LIMIT:raise ValueError("invalid Dreamcast VMU/flash size "+str(f))
    directory(private,create=True)
    return private

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("rom",type=Path)
    parser.add_argument("--override",action="append",default=[])
    args=parser.parse_args()
    try: qualify(Path("/data"),args.rom,args.override)
    except (ValueError,OSError,UnicodeError) as e:
        print("Dreamcast profile refused: "+str(e),file=sys.stderr);return 69
    return 0

if __name__=="__main__":sys.exit(main())

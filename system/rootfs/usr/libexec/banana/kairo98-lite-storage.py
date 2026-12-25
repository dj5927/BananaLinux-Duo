#!/usr/bin/python3
"""Private Kairo working disk stays in canonical local saves; no conversion."""
import argparse
import importlib.util
from pathlib import Path
import stat
import os
import re
import sys

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("raw",HERE/"raw-console-saves.py")
raw=importlib.util.module_from_spec(spec);spec.loader.exec_module(raw)
EXT={".hdi",".nhd",".fdi",".d88",".88d",".d98",".98d",".nfd",".fdd",".dcp",".dcu",".hdm",".xdf"}

def guard(data,rom,overrides,template=Path("/etc/banana/retroarch.cfg")):
    if not rom.is_absolute() or ".." in rom.parts or not rom.is_relative_to(data/"roms/pc98") or rom.suffix.lower() not in EXT:
        raise ValueError("Kairo requires a supported uncompressed local PC-98 disk image")
    raw.ensure_path(rom,stat.S_ISREG)
    if not rom.stat().st_size:raise ValueError("empty disk")
    raw.ensure_path(data/"saves",stat.S_ISDIR)
    if raw.paired(data):raise ValueError("Kairo working disks are not qualified for paired save sync")
    # ra-settings stages the selected core's native files and deliberately
    # links unrelated cores. Inspect only actual Kairo overrides, and follow
    # a generated link only back to this canonical card Kairo directory.
    source=data/"retroarch/config/Kairo98"
    expected={b"savefile_directory":os.fsencode(data/"saves"),
              b"sort_savefiles_enable":b"false",b"sort_savefiles_by_content_enable":b"false",
              b"savefiles_in_content_dir":b"false"}
    def check(path,global_cfg=False,generated=False):
        if not path.exists() and not path.is_symlink():return
        if path.is_symlink():
            target=path.resolve(strict=True)
            if not generated or not target.is_relative_to(source):
                raise ValueError("unsafe Kairo override link")
            path=target
        blob=raw.read_small(path)
        if re.search(rb"(?m)^\s*#include\b",blob):
            raise ValueError("Kairo override includes another config")
        values={}
        for key,val in raw.lines(blob):
            if key in expected or key==b"savefile_use_sram":
                values.setdefault(key,[]).append(val)
            if key in (b"config_directory",b"rgui_config_directory") and not generated:
                # RA stores canonical HOME-relative paths as ~/config when
                # its menu saves. run-retroarch fixes HOME to /data/retroarch;
                # this exact alias is therefore the same native directory.
                if val==b"~/config":
                    raw.ensure_path(data/"retroarch/config",stat.S_ISDIR,absent=True)
                elif val not in (b"default",os.fsencode(data/"retroarch/config")):
                    raise ValueError("custom RetroArch config directory; preserve existing Kairo files")
        for key,vals in values.items():
            if vals!=[expected.get(key)]:
                raise ValueError("Kairo working disk requires canonical save directory; preserve existing override")
        if global_cfg and values.get(b"savefile_directory")!=[expected[b"savefile_directory"]]:
            raise ValueError("Kairo working disk needs canonical default save directory")
    def check_core(directory,generated=False):
        if not directory.exists() and not directory.is_symlink():return
        raw.ensure_path(directory,stat.S_ISDIR)
        for count,file in enumerate(directory.iterdir(),1):
            if count>512:raise ValueError("too many Kairo native configuration files")
            if file.suffix==".cfg":check(file,generated=generated)
    cfg=data/"retroarch/retroarch.cfg"
    check(cfg if cfg.exists() or cfg.is_symlink() else template,global_cfg=True)
    check_core(source)
    for entry in overrides:
        if not entry:continue
        path=Path(entry)
        if path.is_dir():check_core(path/"Kairo98",generated=True)
        else:check(path,generated=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("rom",type=Path);p.add_argument("--override",action="append",default=[]);a=p.parse_args()
    try:
        if not raw.lite_board():raise ValueError("Duo Lite only")
        guard(Path("/data"),a.rom,a.override)
    except (OSError,ValueError) as e:
        print("Kairo storage: "+str(e),file=sys.stderr);sys.exit(69)

#!/usr/bin/python3
"""Duo Lite first-slot raw PS1 cards only; no state or legacy migration."""
from pathlib import Path
import argparse
import os
import re
import stat
import sys

CORES = {"pcsx_rearmed": "PCSX-ReARMed", "swanstation": "SwanStation"}
EXT = {".chd", ".cue", ".pbp", ".m3u"}
RAW_SIZE = 128 * 1024
SETTING = re.compile(r'^\s*([a-zA-Z0-9_]+)\s*=\s*"?(.*?)"?\s*$')


def regular(path, directory=False, optional=False):
    for parent in reversed(path.parents):
        if not stat.S_ISDIR(parent.lstat().st_mode):
            raise ValueError("unsafe parent " + str(parent))
    try:
        metadata = path.lstat()
    except FileNotFoundError:
        if optional:
            return False
        raise
    if not (stat.S_ISDIR(metadata.st_mode) if directory else stat.S_ISREG(metadata.st_mode)):
        raise ValueError("unsafe path " + str(path))
    return True


def settings(path):
    if not regular(path, optional=True):
        return {}
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "r", encoding="utf-8") as f:
        text = f.read(1024 * 1024 + 1)
    if len(text) > 1024 * 1024 or re.search(r"(?m)^\s*#include\b", text):
        raise ValueError("unsupported configuration include or size: " + str(path))
    result = {}
    for line in text.splitlines():
        m = SETTING.fullmatch(line)
        if m:
            result.setdefault(m[1], []).append(m[2])
    return result


def validate_config(path, required):
    for name, values in settings(path).items():
        if name in required and (len(values) != 1 or values[0] != required[name]):
            raise ValueError("conflicting PS1 save/state setting; preserve your override: " + str(path) + " " + name)


def guards(root, core, rom, overrides=(), preflight=False):
    if core not in CORES:
        raise ValueError("unqualified PS1 core")
    roms = root/"roms/psx"
    regular(roms, directory=True)
    regular(rom)
    if ".." in rom.parts or not rom.is_relative_to(roms) or rom.suffix.lower() not in EXT or rom.stem in ("", ".", ".."):
        raise ValueError("PS1 card identity requires the canonical PS1 ROM shelf and supported launch file")
    matches, count = [], 0
    for directory, dirs, files in os.walk(roms, followlinks=False):
        for item in dirs:
            regular(Path(directory)/item, directory=True)
        for item in files:
            count += 1
            if count > 100000:
                raise ValueError("PS1 ROM list too large for safe identity comparison")
            p = Path(directory)/item
            if p.stem.casefold() == rom.stem.casefold() and p.suffix.lower() in EXT:
                regular(p)
                matches.append(p)
    if matches != [rom]:
        raise ValueError("Ambiguous PS1 basename. Use a distinct ROM name/playlist before sharing memory cards.")
    common = root/"saves/psx"
    states = root/"states/psx"/core
    for path in (root/"saves", root/"states", common, states.parent, states):
        if not regular(path, directory=True, optional=True):
            path.mkdir()
    name = rom.stem + ".srm"
    canonical = common/name
    # Do not copy, delete or silently reinterpret existing flat, named-core or
    # standalone cards. Owner can deliberately import a known first-slot raw
    # file into the new canonical path after verifying its ROM association.
    if not regular(canonical, optional=True):
        for directory in (root/"saves", root/"saves/PCSX-ReARMed", root/"saves/SwanStation"):
            if directory.exists():
                regular(directory, directory=True)
                if any(p.name.casefold() == name.casefold() for p in directory.iterdir()):
                    raise ValueError("Legacy PS1 save exists; verify ROM identity before importing its raw card.")
    for p in common.iterdir():
        if p.name.casefold() != name.casefold():
            continue
        regular(p)
        if p != canonical or p.stat().st_size != RAW_SIZE:
            raise ValueError("ambiguous case or invalid raw PS1 first-slot card size")
        with p.open("rb") as f:
            if f.read(2) != b"MC":
                raise ValueError("invalid raw PS1 memory-card header")
    required = {
        "savefile_directory": str(common), "savestate_directory": str(states),
        "sort_savefiles_enable": "false", "sort_savefiles_by_content_enable": "false",
        "savefiles_in_content_dir": "false", "sort_savestates_enable": "false",
        "sort_savestates_by_content_enable": "false", "savestates_in_content_dir": "false",
        "block_sram_overwrite": "true",
    }
    # The shared launcher journal recognizes canonical RetroArch key lines.
    # Refuse ambiguous global paths or duplicate/unparseable protected keys,
    # instead of risking a different saved path after an interrupted session.
    global_cfg = root/"retroarch/retroarch.cfg"
    if not preflight and global_cfg.parent.exists():
        global_values = settings(global_cfg)
        for name in required:
            values = global_values.get(name, [])
            if len(values)>1:
                raise ValueError("ambiguous global save/state setting: "+name)
            if name in ("savefile_directory","savestate_directory") and values:
                legacy = str(root/("saves" if name=="savefile_directory" else "states"))
                if values[0] != legacy:
                    raise ValueError("custom global save/state directory; preserve its existing data: "+name)
        if global_cfg.exists():
            with global_cfg.open(encoding="utf-8") as f:
                for line in f:
                    match=SETTING.fullmatch(line.rstrip("\n"))
                    if match and match[1] in required and not re.fullmatch(
                            r'[a-z_]+ = "[^"\n]*"\n?',line):
                        raise ValueError("noncanonical global save/state setting: "+match[1])
    swan_options={"swanstation_MemoryCards_Card1Type": "Libretro",
                  "swanstation_GPU_Renderer": "Software"}
    if core == "swanstation" and (root/"banana").exists():
        validate_config(root/"banana/swanstation.conf", swan_options)
    configs = root/"retroarch/config"/CORES[core]
    if configs.exists() or configs.is_symlink():
        regular(configs, directory=True)
        for p in configs.iterdir():
            if p.suffix == ".cfg":
                validate_config(p, required)
            if core == "swanstation" and p.suffix == ".opt":
                validate_config(p, swan_options)
    if core == "swanstation":
        globalopts = root/"retroarch/retroarch-core-options.cfg"
        if globalopts.parent.exists():
            validate_config(globalopts, swan_options)
    for p in overrides:
        if not p.exists() and not p.is_symlink():
            continue
        if p.is_dir():
            regular(p,directory=True)
            count=0
            for directory,dirs,files in os.walk(p,followlinks=False):
                for item in dirs: regular(Path(directory)/item,directory=True)
                for item in files:
                    count+=1
                    if count>4096: raise ValueError("PS1 override set too large")
                    f=Path(directory)/item
                    regular(f)
                    if f.suffix==".cfg": validate_config(f,required)
                    if core=="swanstation" and f.suffix in (".opt",".cfg"):
                        validate_config(f,swan_options)
        else:
            validate_config(p, required)
            if core=="swanstation": validate_config(p,swan_options)
    return required


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("core", choices=CORES)
    p.add_argument("rom", type=Path)
    p.add_argument("--override", type=Path, action="append", default=[])
    p.add_argument("--preflight", action="store_true", help="launcher check; full global guard repeats after journal recovery")
    args = p.parse_args()
    try:
        if Path("/etc/banana/board").read_text().strip() != "duolite":
            # Same raw first-slot card and per-core state policy, only after
            # the SM owner/data/game admission used by the common save helper.
            import importlib.util
            spec=importlib.util.spec_from_file_location("raw",Path(__file__).resolve().with_name("raw-console-saves.py"))
            raw=importlib.util.module_from_spec(spec);spec.loader.exec_module(raw)
            if not raw.lite_board():
                raise ValueError("Duo Lite or admitted SM7750 storage profile only")
        guards(Path("/data"), args.core, args.rom, args.override, args.preflight)
    except (ValueError, OSError) as e:
        print("PS1 storage: "+str(e),file=sys.stderr)
        sys.exit(1)

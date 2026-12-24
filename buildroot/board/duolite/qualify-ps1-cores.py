#!/usr/bin/env python3
"""Only advertise pinned installed SwanStation when the candidate package passes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess

HERE = Path(__file__).resolve().parent
CONTRACT = json.loads((HERE/"swanstation-source-contract.json").read_text())
SWAN = "usr/lib/libretro/swanstation_libretro.so"
PCSX = "usr/lib/libretro/pcsx_rearmed_libretro.so"
MARKER = "etc/banana/swanstation-qualified"
EXPECTED = CONTRACT["commit"]+"\n"
EXPORTS = {"retro_api_version", "retro_init", "retro_deinit", "retro_run", "retro_load_game",
           "retro_unload_game", "retro_set_environment", "retro_get_system_info",
           "retro_get_system_av_info", "retro_get_memory_data", "retro_get_memory_size"}


def exact_file(root, rel):
    f=root/rel
    if f.resolve(strict=True) != f or not f.is_file() or f.is_symlink():
        raise ValueError("non-regular staged package file: "+rel)
    return f


def verify(root):
    for row in CONTRACT["files"]:
        data=exact_file(root,"usr/share/licenses/swanstation/"+row["target"]).read_bytes()
        framed=b"blob "+str(len(data)).encode()+b"\0"+data
        if (len(data)!=row["bytes"] or hashlib.sha1(framed).hexdigest()!=row["git_blob"]
                or hashlib.sha256(data).hexdigest()!=row["sha256"]):
            raise ValueError("SwanStation source notice mismatch: "+row["source"])
    for rel in (PCSX, SWAN):
        f=exact_file(root, rel)
        with f.open("rb") as fp:
            h=fp.read(64)
        if len(h)!=64 or h[:7]!=b"\x7fELF\x02\x01\x01" or struct.unpack_from("<HH",h,16)!=(3,183):
            raise ValueError("not an AArch64 shared core: "+rel)
        if not 4096 <= f.stat().st_size <= 64*1024*1024:
            raise ValueError("unexpected core length")
        # A renamed PCSX binary cannot qualify the SwanStation route. This
        # checks compiled identity, not in-game behavior or JIT correctness.
        if rel==SWAN:
            raw=f.read_bytes()
            if not all(x in raw for x in (b"SwanStation\0", b"1.0.0 631f0fb\0")):
                raise ValueError("wrong SwanStation compiled identity")
            if b"Banana Lite software-only renderer\0" not in raw:
                raise ValueError("SwanStation missing Lite software-only compile guard")

        r=subprocess.run(["readelf","-W","-l","-d","--dyn-syms",f],capture_output=True,text=True,timeout=15,
                         check=True,env={**os.environ,"LC_ALL":"C"})
        if r.stderr or not re.search(r"(?m)^\s*DYNAMIC\s",r.stdout) or re.search(r"(?m)^\s*INTERP\s|\((?:RPATH|RUNPATH)\)",r.stdout):
            raise ValueError("not an ordinary libretro shared object")
        symbols=set(re.findall(r"\bFUNC\s+(?:GLOBAL|WEAK)\s+DEFAULT\s+[1-9][0-9]*\s+(retro_[A-Za-z0-9_]+)",r.stdout))
        if not EXPORTS <= symbols:
            raise ValueError("missing libretro exports: "+rel)
        needed=set(re.findall(r"\(NEEDED\).*?\[([^\]]+)\]",r.stdout))
        if not needed:
            raise ValueError("no native dependency list")
        for lib in needed:
            if not re.fullmatch(r"[A-Za-z0-9_.+-]+",lib):
                raise ValueError("unexpected ELF dependency")
            found=False
            for directory in ("lib","usr/lib","lib64","usr/lib64"):
                path=root/directory/lib
                try:
                    f=path.resolve(strict=True)
                except OSError:
                    continue
                if not f.is_relative_to(root) or not f.is_file():
                    continue
                with f.open("rb") as fp:
                    eh=fp.read(20)
                if len(eh)==20 and eh[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",eh,18)[0]==183:
                    found=True
                    break
            if not found:
                raise ValueError("missing native direct dependency: "+lib)


def stage(root):
    p=root/MARKER
    if p.is_symlink() or p.parent.resolve(strict=True)!=p.parent:
        raise ValueError("unsafe qualification marker")
    p.unlink(missing_ok=True)
    if not (root/SWAN).exists():
        return False
    if not re.search(r"(?m)^\[psx\]\s*$",exact_file(root,"etc/banana/systems.conf").read_text()):
        raise ValueError("must qualify PCSX PS1 shelf before SwanStation")
    verify(root)
    p.write_text(EXPECTED)
    return True


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    root=p.parse_args().root
    if root!=root.resolve(strict=True) or root==Path("/") or not root.is_dir():
        p.error("canonical build staging directory required")
    print("SwanStation source/package candidate admitted" if stage(root) else "SwanStation absent, not admitted")

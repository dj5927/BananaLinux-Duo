#!/usr/bin/env python3
"""Package-only proof. Never write board owner or installation marker."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess

spec=importlib.util.spec_from_file_location("systems", Path(__file__).with_name("qualify-systems.py"))
q=importlib.util.module_from_spec(spec)
spec.loader.exec_module(q)

def check(root, evidence, qemu):
    root=root.resolve(strict=True)
    evidence=evidence.resolve(strict=True)
    if evidence.is_relative_to(root):
        raise ValueError("Evidence must be outside the staged root")
    if any((root / p).exists() or (root / p).is_symlink()
           for p in (q.EASYRPG_OWNER, q.EASYRPG_RECEIPT, "etc/banana/update-enabled")):
        raise ValueError("Not a dormant package-only target")
    def file(rel, maxsize=64<<20):
        p=q.get(root,rel)
        if p is None or not 0<p.stat().st_size<=maxsize:
            raise ValueError("Missing or invalid "+rel)
        return p
    def sha(p):
        with p.open("rb") as f:
            return hashlib.file_digest(f,"sha256").hexdigest()
    def run(args, timeout=30):
        return subprocess.run(args,env={"PATH":os.defpath,"LC_ALL":"C","SDL_VIDEODRIVER":"dummy","SDL_AUDIODRIVER":"dummy","HOME":str(evidence),
                                   "XDG_CONFIG_HOME":str(evidence/"config"),"XDG_STATE_HOME":str(evidence/"state")},
                              stdin=subprocess.DEVNULL,cwd=evidence,
                              text=True,capture_output=True,check=True,timeout=timeout).stdout
    if file(q.EASYRPG_PACKAGE,128).read_bytes()!=b"duolite-easyrpg-stock-sdl-v1\n":
        raise ValueError("Wrong package marker")
    for rel,digest in q.EASYRPG_LICENSES.items():
        if sha(file(rel,1<<20))!=digest:
            raise ValueError("License mismatch: "+rel)
    player=file(q.EASYRPG_PLAYER)
    sdl=file(q.EASYRPG_SDL)
    if player!=root/q.EASYRPG_PLAYER or not q.launcher(root,q.EASYRPG_PLAYER):
        raise ValueError("Noncanonical Player")
    if not all(q.arm64_elf(root,p) for p in (q.EASYRPG_PLAYER,q.EASYRPG_SDL)):
        raise ValueError("Bad ARM64 Player/SDL")
    dynamic=run(["readelf","-W","-l","-d",str(player)])
    if "[Requesting program interpreter: /lib/ld-linux-aarch64.so.1]" not in dynamic or re.search(r"\((?:RPATH|RUNPATH)\)",dynamic):
        raise ValueError("Unexpected loader/search path")
    needed=re.findall(r"\(NEEDED\).*?\[([^\]]+)\]",dynamic)
    if "libSDL2-2.0.so.0" not in needed:
        raise ValueError("Not linked to stock SDL")
    for lib in needed:
        if not re.fullmatch(r"[A-Za-z0-9_.+-]+",lib) or not any(q.arm64_elf(root,f"{d}/{lib}") for d in ("usr/lib","lib")):
            raise ValueError("Unresolved direct ARM library "+lib)
    # QEMU loader --list resolves transitive dependencies. --help proves actual
    # entrypoint startup without content, DRM or controller claims.
    loader=file("lib/ld-linux-aarch64.so.1")
    command=[qemu,"-cpu","cortex-a72","-L",str(root),str(loader),"--inhibit-cache","--library-path",f"{root}/usr/lib:{root}/lib"]
    (evidence/"player-readelf.txt").write_text(dynamic)
    try:
        listed=run(command+["--list",str(player)])
    except subprocess.CalledProcessError as error:
        (evidence/"player-loader.txt").write_text((error.stdout or "")+(error.stderr or ""))
        raise
    (evidence/"player-loader.txt").write_text(listed)
    if "not found" in listed or "libSDL2-2.0.so.0" not in listed:
        raise ValueError("Unresolved loader closure")
    for name in re.findall(r"=>\s+(/[^\s]+)",listed):
        if not Path(name).resolve(strict=True).is_relative_to(root):
            raise ValueError("Loader escaped staged runtime: "+name)
    helptext=run(command+[str(player),"--help"],60)
    if "--help" not in helptext or not ("EasyRPG" in helptext or "easyrpg" in helptext):
        raise ValueError("Unexpected real Player help")
    for name,content in (("player-help.txt",helptext),):
        (evidence/name).write_text(content)
    result={"format":"duolite-easyrpg-package-only-v1","physical_owner_proven":False,
            "sources":q.EASYRPG_SOURCES,"player_sha256":sha(player),"sdl_sha256":sha(sdl),
            "player_bytes":player.stat().st_size,"sdl_bytes":sdl.stat().st_size,"needed":needed,
            "license_sha256":q.EASYRPG_LICENSES}
    (evidence/"package-only.json").write_text(json.dumps(result,indent=2)+"\n")
    print("PASS: actual ARM64 package entrypoint; physical owner remains unqualified")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("evidence",type=Path)
    p.add_argument("--qemu",required=True)
    args=p.parse_args()
    check(args.root,args.evidence,args.qemu)

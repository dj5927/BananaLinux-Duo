#!/usr/bin/env python3
"""Positive/negative image qualification using real AArch64 ELF stubs, not a game."""
import argparse
import hashlib, importlib.util, json, os, subprocess, tempfile, shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location("qual",ROOT/"buildroot/board/duolite/qualify-systems.py")
Q=importlib.util.module_from_spec(spec);spec.loader.exec_module(Q)
p=argparse.ArgumentParser();p.add_argument("--cc",type=Path,required=True);p.add_argument("--licenses",type=Path,required=True)
a=p.parse_args()
with tempfile.TemporaryDirectory(prefix="easyrpg-receipt-fixture-") as temp:
    w=Path(temp);root=w/"target";root.mkdir()
    def put(rel,data,mode=0o644):
        x=root/rel;x.parent.mkdir(parents=True,exist_ok=True)
        x.write_bytes(data if isinstance(data,bytes) else data.encode());x.chmod(mode);return x
    library=root/Q.EASYRPG_SDL;library.parent.mkdir(parents=True)
    (w/"sdl.c").write_text("int SDL_Init(unsigned flags){return (int)flags;}\n")
    subprocess.run([a.cc,"-shared","-fPIC","-Wl,-soname,libSDL2-2.0.so.0",str(w/"sdl.c"),"-o",str(library)],check=True)
    (w/"player.c").write_text("extern int SDL_Init(unsigned); int main(){return SDL_Init(0);}\n")
    player=root/Q.EASYRPG_PLAYER;player.parent.mkdir(parents=True)
    subprocess.run([a.cc,str(w/"player.c"),str(library),"-o",str(player)],check=True)
    # Copy the actual toolchain libc provider, never a real donor game engine.
    libc=Path(subprocess.check_output([a.cc,"-print-file-name=libc.so.6"],text=True).strip()).resolve(strict=True)
    shutil.copy2(libc,root/"usr/lib/libc.so.6")
    put("usr/bin/bananafront",player.read_bytes(),0o755)
    put("usr/libexec/banana/run-rpg","#!/bin/sh\n",0o755);put("usr/libexec/banana/run-rpg-duolite","#!/bin/sh\n",0o755)
    put(Q.EASYRPG_OWNER,"duolite-easyrpg-owner-v1\n")
    put(Q.EASYRPG_PACKAGE,"duolite-easyrpg-stock-sdl-v1\n")
    for rel,digest in Q.EASYRPG_LICENSES.items():
        lic=(a.licenses/Path(rel).name).read_bytes()
        assert hashlib.sha256(lic).hexdigest()==digest
        put(rel,lic)
    receipt=dict(Q.EASYRPG_SOURCES,owner="duolite-easyrpg-owner-v1",player_sha256=hashlib.sha256(player.read_bytes()).hexdigest(),
                 sdl_sha256=hashlib.sha256(library.read_bytes()).hexdigest())
    target=put(Q.EASYRPG_RECEIPT,json.dumps(receipt))
    registry="[easyrpg]\nrun = /usr/libexec/banana/run-rpg easyrpg %ROM%\n[mkxp]\nrun = /usr/libexec/banana/run-rpg mkxp %ROM%\n"
    assert Q.easyrpg_qualified(root)
    assert "easyrpg" in Q.render(registry,root,easyrpg_enabled=False)[1]
    text,hidden=Q.render(registry,root,easyrpg_enabled=True)
    assert "easyrpg" not in hidden and "mkxp" in hidden
    assert "run = /usr/libexec/banana/run-rpg-duolite easyrpg %ROM%" in text
    receipt["sdl_sha256"]="0"*64;target.write_text(json.dumps(receipt))
    assert not Q.easyrpg_qualified(root)
    assert "easyrpg" in Q.render(registry,root,easyrpg_enabled=True)[1]
print("PASS AArch64 ELF receipt fixture, exact published licenses/SDL ABI, opt-in and immutable owner gates, no MKXP")

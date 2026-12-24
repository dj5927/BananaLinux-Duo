#!/usr/bin/env python3
"""Exercise package-only verifier with real ARM ELF *stubs*, no game/physical proof."""
import argparse, importlib.util, subprocess, tempfile, shutil
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--cc",required=True);p.add_argument("--qemu",required=True);p.add_argument("--licenses",type=Path,required=True)
a=p.parse_args()
repo=Path(__file__).resolve().parents[2]
s=importlib.util.spec_from_file_location("v",repo/"buildroot/board/duolite/verify-easyrpg-package-only.py")
v=importlib.util.module_from_spec(s);s.loader.exec_module(v);q=v.q
with tempfile.TemporaryDirectory(prefix="easyrpg-package-only-") as td:
    w=Path(td);root=w/"root";root.mkdir();evidence=w/"evidence";evidence.mkdir()
    def put(rel,data):
        f=root/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data);return f
    def build(code, dest, *args):
        c=w/"src.c";c.write_text(code);dest.parent.mkdir(parents=True,exist_ok=True)
        subprocess.run([a.cc,str(c),*args,"-o",str(dest)],check=True)
    sdl=root/q.EASYRPG_SDL
    build("int SDL_Init(unsigned x){return x;}\n",sdl,"-shared","-fPIC","-Wl,-soname,libSDL2-2.0.so.0")
    player=root/q.EASYRPG_PLAYER
    build('#include <stdio.h>\nextern int SDL_Init(unsigned);int main(){puts("EasyRPG TEST STUB --help");return SDL_Init(0);}\n',player,str(sdl))
    for dll in ("libc.so.6","ld-linux-aarch64.so.1"):
        lib=Path(subprocess.check_output([a.cc,"-print-file-name="+dll],text=True).strip()).resolve(strict=True)
        dest=root/("usr/lib" if dll=="libc.so.6" else "lib")/dll
        dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(lib,dest)
    for rel in q.EASYRPG_LICENSES: put(rel,(a.licenses/Path(rel).name).read_bytes())
    put(q.EASYRPG_PACKAGE,b"duolite-easyrpg-stock-sdl-v1\n")
    v.check(root,evidence,a.qemu)
    assert b'"physical_owner_proven": false' in (evidence/"package-only.json").read_bytes()
    assert not (root/q.EASYRPG_OWNER).exists() and not (root/q.EASYRPG_RECEIPT).exists()
    stale=put(q.EASYRPG_OWNER,b"invalid")
    try:
        v.check(root,evidence,a.qemu)
    except ValueError as exc:
        assert "dormant" in str(exc)
    else: raise AssertionError("accepted an owner marker")
    stale.unlink()
    sdl.unlink()
    try:
        v.check(root,evidence,a.qemu)
    except ValueError: pass
    else: raise AssertionError("accepted missing SDL")
print("PASS verifier fixture only: actual ARM64 ELF stubs, QEMU loader/help, no owner marker, negative cases")

#!/usr/bin/env python3
"""Private stage allowlist fixture with ARM64 ELF stubs, never real game/owner proof."""
import argparse, importlib.util, subprocess, tempfile, shutil
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--cc",required=True);p.add_argument("--qemu",required=True);p.add_argument("--licenses",type=Path,required=True)
a=p.parse_args()
repo=Path(__file__).resolve().parents[2]
s=importlib.util.spec_from_file_location("v",repo/"buildroot/board/duolite/verify-easyrpg-package-only.py")
v=importlib.util.module_from_spec(s);s.loader.exec_module(v);q=v.q
with tempfile.TemporaryDirectory(prefix="easyrpg-package-only-") as td:
    w=Path(td);package=w/"package";root=package/"build/target";root.mkdir(parents=True);evidence=package/"evidence";evidence.mkdir()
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
    ref="ab"*20
    helper=importlib.util.spec_from_file_location("stage",repo/"tools/duolite/stage-easyrpg-private.py")
    st=importlib.util.module_from_spec(helper);helper.loader.exec_module(st)
    for n in ("resolved.config","recursive-dependencies.txt","cache-paths.txt","repo-head.txt","buildroot-head.txt","QUALIFICATION-ONLY.txt"):
        value={"resolved.config":"BR2_PACKAGE_DUO_EASYRPG_PLAYER=y\nBR2_PACKAGE_DUO_EASYRPG_LIBLCF=y\nBR2_JLEVEL=2\n",
               "repo-head.txt":ref,"buildroot-head.txt":st.PIN}.get(n,"fixture only")
        (evidence/n).write_text(value+"\n")
    out=w/"transfer";st.stage(package,out,ref)
    assert (out/"easyrpg-player").read_bytes()==player.read_bytes()
    assert not (out/"easyrpg-player").stat().st_mode & 0o111
    assert set(x.name for x in out.iterdir())==set(st.EVIDENCE)|{"manifest.json","easyrpg-player","libSDL2-2.0.so.0","PLAYER-COPYING","LIBLCF-COPYING"}
    forbidden=put("lib/firmware/fake.bin",b"fixture")
    try:st.stage(package,w/"bad",ref)
    except ValueError: pass
    else:raise AssertionError("unexpected firmware accepted")
    assert not (w/"bad").exists()
    forbidden.unlink();forbidden.parent.rmdir()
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
print("PASS private stage fixture only: exact allowlist ARM64 stubs, no owner marker or executable transfer mode, firmware refused")

#!/usr/bin/env python3
"""Actual quarantined ELF + ROM-free native save probe. No hardware/activation receipt."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import stat
import subprocess

REPO=Path(__file__).resolve().parents[2]
GB="2b7130a3b9499c699ca67a2714766ed409339a89"
MG="143adf5aa2a60c6036810b0cd72445e13d74b0e6"
BR="679b9ead7620bbf193620d1ebf56f53c1764d37a"
SOURCES={"gbads":{"commit":GB,"archive_sha256":"bee16a6c3dc394b8a3bdc0e1e35267dcf934fb9331d45f4bcdb975dbff791262"},
         "mgba":{"commit":MG,"archive_sha256":"32d73531d0fe743cfb27c0e11fb4869d495f6fd6a0162353fb73e29c26af64a7"},
         "sdl2":{"version":"2.32.10","archive_sha256":"5f5993c530f084535c65a6879e9b26ad441169b3e25d789d83287040a9ca5165"}}
LICENSES={
 "gbads/LICENSE":"3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986",
 "mgba/LICENSE":"fab3dd6bdab226f1c08630b1dd917e11fcb4ec5e1e020e2c16f83a0a13863e85",
 "mgba/src/third-party/inih/LICENSE.txt":"9ae3b39e83e9158e44b67733baa3bb2d84e80efdcfb14a5820210a42c7abdf7f",
 "mgba/src/third-party/zlib/README":"fc2c3368901700f0acdeb1d8afeaca5923296768ec6824ecdf627aac396001fd",
 "sdl2/LICENSE.txt":"97f35b302b361680ec1e891e95d2d52097bb95abff361434916d99dc1305f127",
 "gbads/third_party/libwebp/COPYING":"5aec868f669e384a22372a4e8a1a6cd7d44c64cd451f960ca69cc170d1e13acf",
 "gbads/third_party/rcheevos/LICENSE":"bf820c034966a3b6be050bb85f94ec841a0b972bd5d477e362337d0574b5c219",
 "gbads/third_party/rzstd/LICENSE.txt":"eafddeb09a00ae0314ee5e75865a209ee2a521af5a10d73fe6d9f97fa42e6d02",
 "gbads/third_party/wayland/COPYING-wayland":"6eefcb023622a463168a5c20add95fd24a38c7482622a9254a23b99b7c153061",
 "gbads/third_party/wayland/COPYING-wayland-protocols":"f1a2b233e8a9a71c40f4aa885be08a0842ac85bb8588703c1dd7e6e6502e3124",
 "gbads/third_party/mgba-shaders/UPSCALERS-LICENSE.txt":"3e2ca2f3e186f499862466fa692f4f7b531f8e32acfb69b7886510c6dee2e1ff",
 "gbads/wiki/Licenses.md":"33e25b31deb76d80a8e4c2013b89cbe989f6c24a7ca7f80a2e2830246303d4e2",
 "gbads/assets/fonts/Jost-OFL.txt":"3cc70947dfb71a1afa639b26efa7939e792c9dbf32652332aab57c356697f77b"
}
for lang in ("JP","KR","SC","TC"):
    LICENSES[f"gbads/assets/fonts/NotoSans{lang}-OFL.txt"]="1c05c68c34f9708415aada51f17e1b0092d2cea709bf4a94cd38114f9e73d7d9"

def require(ok,msg):
    if not ok: raise ValueError(msg)
def regular(p,maxsize=64<<20):
    st=p.lstat()
    require(stat.S_ISREG(st.st_mode) and 0<st.st_size<=maxsize and p.resolve()==p.absolute(),f"Invalid file {p}")
    return p
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def run(args,cwd,env=None,expected=0,timeout=180):
    r=subprocess.run([str(x) for x in args],cwd=cwd,env=env,stdin=subprocess.DEVNULL,
                     capture_output=True,text=True,timeout=timeout)
    require(r.returncode==expected,f"Command failed exit={r.returncode}: {args[0]}\n{r.stderr[-3000:]}")
    return r
def elf_root(root,rel):
    f=(root/rel).resolve(strict=True)
    require(f.is_relative_to(root),f"Root path escapes: {rel}")
    return regular(f)
def forbid_stage(build):
    root=build/"target"
    for rel in ("usr/lib/banana/gbads","usr/libexec/banana/run-gbads-lite",
      "etc/banana/duolite-gbads-owner-qualified","etc/banana/update-enabled",
      "lib/firmware","usr/lib/firmware","usr/bin/gba-ds"):
        require(not (root/rel).exists() and not (root/rel).is_symlink(),f"Unexpected runtime/firmware: {rel}")
    images=build/"images"
    require(not images.is_symlink() and (not images.exists() or not any(images.iterdir())),"Unexpected image output")

def verify(out,qemu,transfer=None):
    out=out.resolve(strict=True)
    build=out/"build"; root=(build/"target").resolve(strict=True); evidence=(out/"evidence").resolve(strict=True)
    require(root.is_relative_to(out) and evidence.is_relative_to(out),"Escaping build/evidence paths")
    forbid_stage(build)
    g=build/"build"/f"banana-gbads-{GB}"; m=build/"build"/f"banana-gbads-mgba-{MG}"
    source={"gbads":g,"mgba":m,"sdl2":build/"build/sdl2-2.32.10"}
    cache=Path(os.environ["BR2_DL_DIR"])
    require(cache.is_dir() and cache.resolve()==cache.absolute(),"Unexpected download cache")
    archives={"gbads":cache/"banana-gbads"/f"banana-gbads-{GB}.tar.gz",
          "mgba":cache/"banana-gbads-mgba"/f"banana-gbads-mgba-{MG}.tar.gz",
          "sdl2":cache/"sdl2/SDL2-2.32.10.tar.gz"}
    for name,archive in archives.items():
        require(sha(regular(archive))==SOURCES[name]["archive_sha256"],"Source archive digest mismatch: "+name)
    require(regular(evidence/"buildroot-head.txt",128).read_text().strip()==BR,"Wrong Buildroot")
    head=regular(evidence/"repo-head.txt",128).read_text().strip()
    require(re.fullmatch("[0-9a-f]{40}",head) and (not os.environ.get("GITHUB_SHA") or head==os.environ["GITHUB_SHA"]),"Wrong repo HEAD")
    lic={}
    for rel,h in LICENSES.items():
        rootname,p=rel.split("/",1)
        f=regular(source[rootname]/p,1<<20)
        require(sha(f)==h,"License bytes disagree: "+rel)
        lic[rel]=f
    binary=regular(g/"build/banana-lite/gba-ds")
    sdl=elf_root(root,"usr/lib/libSDL2-2.0.so.0")
    loader=elf_root(root,"lib/ld-linux-aarch64.so.1")
    fixture=out/"rom-free";fixture.mkdir(mode=0o700)
    env={"PATH":os.defpath,"LC_ALL":"C","SDL_VIDEODRIVER":"dummy","SDL_AUDIODRIVER":"dummy",
         "HOME":str(fixture),"XDG_CONFIG_HOME":str(fixture),"XDG_DATA_HOME":str(fixture)}
    for f in (binary,sdl):
        h=run(["readelf","-W","-h",f],fixture,env).stdout
        require("AArch64" in h and "ELF64" in h,"Not target ARM64 ELF")
    dy=run(["readelf","-W","-h","-l","-d","-s",binary],fixture,env).stdout
    require("[Requesting program interpreter: /lib/ld-linux-aarch64.so.1]" in dy and
            not re.search(r"\((?:RPATH|RUNPATH)\)",dy),"Unexpected interpreter/rpath")
    # Whole native linker build, not a version-only stub: no GC and explicit
    # SDL dependency; native UI and core symbols survive quarantine.
    for symbol in ("ui_init","ui_present","emu_open","game_run"):
        require(re.search(r"\b"+symbol+r"\b",dy),"Native source symbol absent: "+symbol)
    needed=re.findall(r"\(NEEDED\).*?\[([^\]]+)\]",dy)
    require("libSDL2-2.0.so.0" in needed,"SDL2 not linked")
    # Hash the proof, not the entire verbose symbol listing.
    dynamic=run(["readelf","-W","-h","-l","-d",binary],fixture,env).stdout
    libs=f"{root}/usr/lib:{root}/lib"
    base=[qemu,"-cpu","cortex-a72","-L",root]
    listed=run(base+[loader,"--inhibit-cache","--library-path",libs,"--list",binary],fixture,env).stdout
    require("not found" not in listed and "libSDL2-2.0.so.0" in listed,"Unresolved actual loader closure")
    for path in re.findall(r"=>\s+(/[^\s]+)",listed):
        require(Path(path).resolve(strict=True).is_relative_to(root),"Loader escaped owned target: "+path)
    guest=base+["-E",f"LD_LIBRARY_PATH={libs}",binary]
    version=run(guest+["--version"],fixture,env)
    require(version.stdout=="GBA DS 1.9.1\n" and not version.stderr,"Wrong actual quarantine version")
    for args in ([],["--supported","absent.gba"],["--help"]):
        r=run(guest+args,fixture,env,expected=2)
        require(not r.stdout and r.stderr=="GBA DS: Duo Lite compile qualification only\n","Unexpected runtime guard")
    require(not any(fixture.iterdir()),"Quarantine entrypoint wrote files")
    # Build ROM-free exact native transaction/VFile probes against the
    # actual private static mGBA. No stock async facade or ROM execution.
    b=m/"buildroot-build"
    flags=regular(b/"CMakeFiles/mgba.dir/flags.make",1<<20).read_text()
    match=re.search(r"^C_DEFINES = (.*)$",flags,re.M)
    require(match is not None,"Exact private mGBA flags missing")
    defines=shlex.split(match.group(1));require(all(x.startswith("-D") for x in defines),"Unexpected compile definitions")
    cc=build/"host/bin/aarch64-linux-gcc"
    require(run([cc,"-dumpmachine"],fixture).stdout.strip().startswith("aarch64-"),
            "Unexpected native save probe compiler architecture")
    # The save adapter opens "/" and descends via relative openat. A
    # QEMU prefix remaps "/" to the target root but not relative paths.
    # Use the actual ARM64 target loader and owned libraries explicitly
    # while disabling path rewriting; do not weaken native path checks.
    save_base=[qemu,"-cpu","cortex-a72","-L","/",loader,"--inhibit-cache","--library-path",libs]
    def run_save_probe(exe,*args):
        h=run(["readelf","-W","-h",exe],fixture,env).stdout
        require("AArch64" in h and "ELF64" in h,"Not ARM64 save probe")
        listed=run(save_base+["--list",exe],fixture,env).stdout
        require("not found" not in listed,"Unresolved target save probe closure")
        for path in re.findall(r"=>\s+(/[^\s]+)",listed):
            require(Path(path).resolve(strict=True).is_relative_to(root),"Save probe loader escaped owned target: "+path)
        return run(save_base+[exe,*args],fixture,env,timeout=120)
    probe=fixture/"save-probe"
    run([cc,"-std=gnu11","-O2",*defines,"-I"+str(m/"include"),"-I"+str(b/"include"),
         "-I"+str(REPO/"buildroot/board/duolite"),REPO/"system/tests/gbads-native-raw-save-probe.c",
         regular(b/"libmgba.a"),regular(b/"zlib/libz.a"),"-lm","-lpthread","-ldl","-o",probe],fixture,timeout=120)
    save=run_save_probe(probe)
    require("PASS native libmgba VFile six types: 12 new/padded close/reload fixtures; no ROM" in save.stdout,"Missing actual raw mapping proof")
    transaction=fixture/"transaction-probe"
    run([cc,"-std=gnu11","-O2",*defines,"-I"+str(m/"include"),"-I"+str(b/"include"),
         "-I"+str(REPO/"buildroot/board/duolite"),REPO/"system/tests/gbads-native-transaction-test.c",
         regular(b/"libmgba.a"),regular(b/"zlib/libz.a"),"-lm","-lpthread","-ldl","-o",transaction],fixture,timeout=120)
    txdir=fixture/"transaction-files";txdir.mkdir()
    tx=run_save_probe(transaction,txdir)
    require("PASS native SRAM memfd transaction" in tx.stdout,"Missing actual transaction failure proof")
    (evidence/"gbads-transaction-probe.txt").write_text(tx.stdout+tx.stderr)

    # Exercise the actual built SDL2 software-surface ABI and native
    # frame/touch transport with real fork/memfd under QEMU, no devices.
    transport=fixture/"lower-transport-probe"
    # Package-only builds intentionally do not run staging-finalize, so
    # output/staging (its convenience symlink) need not exist. Query the
    # actual target wrapper's sysroot, as used by the Buildroot package.
    host=(build/"host").resolve(strict=True)
    sysroot_path=Path(run([cc,"-print-sysroot"],fixture,env).stdout.strip())
    require(sysroot_path.is_absolute(),"Target compiler returned nonabsolute sysroot")
    sysroot=sysroot_path.resolve(strict=True)
    require(sysroot.is_dir() and sysroot!=host and sysroot.is_relative_to(host),"Target compiler sysroot escaped build host directory")
    sdl_headers=(sysroot/"usr/include/SDL2").resolve(strict=True)
    require(sdl_headers.is_dir() and sdl_headers.is_relative_to(sysroot),"Target SDL2 include directory escaped sysroot")
    regular(sdl_headers/"SDL.h",1<<20)
    run([cc,"-std=gnu11","-O2","-I"+str(sdl_headers),
         REPO/"buildroot/board/duolite/test-gbads-lower-transport.c",sdl,"-o",transport],fixture,timeout=120)
    transport_r=run(base+["-E",f"LD_LIBRARY_PATH={libs}",transport],fixture,env,timeout=120)
    require("GBADS lower owner:" in transport_r.stdout and "PASS" in transport_r.stdout,"Missing actual transport fixture proof")
    (evidence/"gbads-transport-probe.txt").write_text(transport_r.stdout+transport_r.stderr)
    (evidence/"gbads-readelf.txt").write_text(dynamic)
    (evidence/"gbads-loader.txt").write_text(listed)
    (evidence/"gbads-version.txt").write_text(version.stdout)
    (evidence/"gbads-save-probe.txt").write_text(save.stdout+save.stderr)
    receipt={"format":"duolite-gbads-native-package-only-v1","source_head":head,"buildroot_head":BR,
       "sources":SOURCES,"license_sha256":LICENSES,"binary_sha256":sha(binary),"binary_bytes":binary.stat().st_size,
       "sdl_sha256":sha(sdl),"needed":needed,"native_raw_mapping_probe":True,"native_transaction_probe":True,"native_sdl_transport_probe":True,
       "raw_save_admitted":False,"physical_owner_proven":False,"target_installation":False,
       "public_distribution_approved":False,"bootable_image":False,"ota_enabled":False}
    (evidence/"package-only.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    (evidence/"QUALIFICATION-ONLY.txt").write_text("Native compiled ELF, quarantined entrypoint and ROM-free raw mapping only. No installed runtime, physical owner or shared-save admission.\n")
    if transfer is not None:
        require(transfer.parent.resolve()==transfer.parent.absolute() and not transfer.exists() and not transfer.is_symlink(),"Unsafe transfer")
        transfer.mkdir(mode=0o700)
        allowed=("resolved.config","recursive-dependencies.txt","cache-paths.txt","repo-head.txt","buildroot-head.txt",
          "gbads-readelf.txt","gbads-loader.txt","gbads-version.txt","gbads-save-probe.txt","gbads-transaction-probe.txt","gbads-transport-probe.txt","package-only.json","QUALIFICATION-ONLY.txt")
        files={name:regular(evidence/name,4<<20) for name in allowed}
        files.update({"gba-ds.compile-quarantine.elf":binary,"libSDL2-2.0.so.0":sdl})
        for name,p in lic.items():files["license-"+name.replace("/","-")]=p
        manifest={}
        for name,p in files.items():
            dst=transfer/name;shutil.copyfile(p,dst);dst.chmod(0o644)
            require(sha(dst)==sha(p),"Transfer corruption")
            manifest[name]={"sha256":sha(dst),"bytes":dst.stat().st_size}
        (transfer/"manifest.json").write_text(json.dumps({"format":"gbads-private-package-only-artifact-v1",
          "source_head":head,"files":manifest,"physical_owner_proven":False,"raw_save_admitted":False,
          "public_distribution_approved":False,"bootable_image":False,"ota_enabled":False},indent=2,sort_keys=True)+"\n")
    print("PASS actual quarantine entrypoint, native link, ROM-free raw mapping proof; no runtime admission")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("out",type=Path);p.add_argument("--qemu",required=True);p.add_argument("--transfer",type=Path)
    args=p.parse_args();verify(args.out,args.qemu,args.transfer)

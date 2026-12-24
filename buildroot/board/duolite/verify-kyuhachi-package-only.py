#!/usr/bin/env python3
"""Native package-only proof. No owner/activation marker or device access."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

RUNTIME=Path("usr/lib/banana/kyuhachix/runtime-0.8.1-duolite")
SOURCE_SHA="2af253f845b2a1c38f466a3f0588658c1a3cb33b624b58111256fcbd9aa0697a"
NOTICES={
 "LICENSE":"98a99e1b08e151cff3f48045c180d43b302397138298fc8445e6a41781ef2cb7",
 "NOTICE.md":"47869e80de62780e813fbfcf1d6a588241b2709c09f25969cf47e344b0faa1f3",
 "FluidSynth_AUTHORS.txt":"87fb43b0172262d21a4d39eb1598f8337491d2559ab7039b7aa7c1311e8ddb4e",
 "FluidSynth_LICENSE_LGPL-2.1.txt":"20e50fe7aae3e56378ebf0417d9de904f55a0e61e4df315333e632a4d3555d95",
 "Galmuri-OFL.md":"9a9e5a342c430c3fcf01a408b680f4405d5bf4ac659c931be35f8a1b27ea69c9",
 "MGalmuri-OFL.txt":"c405bbb20b64e4766763cdd793ca51b715df2f79987ee7fd4c1410e70fb82716",
 "Shinonome-LICENSE.txt":"cb1987d249f18384ed9e75058d36ebff4201a37f02381c3e1685b4091a6514da",
}

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def require(cond,msg):
    if not cond:raise ValueError(msg)

def verify(root,evidence,qemu):
    root=root.resolve(strict=True);evidence=evidence.resolve(strict=True)
    require(root!=Path("/") and not evidence.is_relative_to(root),"dedicated package/evidence required")
    for r in ("etc/banana/kyuhachi-owner-qualified","etc/banana/update-enabled","lib/firmware"):
        require(not (root/r).exists() and not (root/r).is_symlink(),"unexpected production/owner/firmware path")
    def file(rel,size=128<<20,exact=False):
        p=(root/rel).resolve(strict=True)
        require(p.is_relative_to(root) and p.is_file() and 0<p.stat().st_size<=size and
                (not exact or p==root/rel),"unexpected staged file: "+str(rel))
        return p
    binary=file(RUNTIME/"kyuhachi-x",exact=True)
    require(binary.stat().st_mode&0o111 and b"Kyuhachi Lite: exact inherited software top lease required" in binary.read_bytes(),"compiled Lite guard missing")
    require(file(RUNTIME/"trial-ready",128,True).read_bytes()==b"kyuhachi-duolite-stock-sdl-package-v2\n","wrong package-only marker")
    for name,wanted in NOTICES.items():
        require(sha(file(RUNTIME/"licenses"/name,1<<20,True))==wanted,"notice mismatch "+name)
    for lib in ("libSDL2-2.0.so.0","libfluidsynth.so.3"):
        p=root/RUNTIME/"lib"/lib
        require(p.is_symlink() and os.readlink(p)=="/usr/lib/"+lib,"not stock dependency symlink")
    sdl=file(Path("usr/lib/libSDL2-2.0.so.0"))
    require(b"SDL_BANANA_PANELS: Duo Lite requires the DSI-1 top lease" in sdl.read_bytes(),"stock Lite SDL lease guard missing")
    # Resolve without relying on the caller's LD_LIBRARY_PATH or host libraries.
    env={"PATH":os.defpath,"LC_ALL":"C","HOME":str(evidence/"home"),"XDG_RUNTIME_DIR":str(evidence/"run"),
         "SDL_VIDEODRIVER":"dummy","SDL_BANANA_PANELS":"top","SDL_BANANA_TOP":"DSI-1",
         "SDL_AUDIODRIVER":"dummy","BANANA_KYUHACHI_HOME":str(evidence/"home"),
         "BANANA_KYUHACHI_LITE_SESSION":"kyuhachi-lite-private-v1","BANANA_KYUHACHI_PANEL":"1"}
    for p in ("home","run","out","states"):(evidence/p).mkdir(exist_ok=True)
    def run(args,extra=None,fds=()):
        return subprocess.run([str(x) for x in args],env={**env,**(extra or {})},stdin=subprocess.DEVNULL,
                              cwd=evidence,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                              text=True,timeout=30,pass_fds=fds)
    elf=run(["readelf","-W","-h","-l","-d",binary])
    require(elf.returncode==0 and "AArch64" in elf.stdout and "ELF64" in elf.stdout and
            "[Requesting program interpreter: /lib/ld-linux-aarch64.so.1]" in elf.stdout and
            not re.search(r"\((?:RPATH|RUNPATH)\)",elf.stdout),"unexpected native ELF")
    (evidence/"kyuhachi-elf.txt").write_text(elf.stdout)
    loader=file(Path("lib/ld-linux-aarch64.so.1"))
    command=[qemu,"-cpu","cortex-a72","-L",root,loader,"--inhibit-cache","--library-path",f"{root}/usr/lib:{root}/lib"]
    listed=run(command+["--list",binary])
    # Preserve the exact closure, even if a provider escapes and qualification fails.
    (evidence/"kyuhachi-loader.txt").write_text(listed.stdout)
    require(listed.returncode==0 and "not found" not in listed.stdout and "libSDL2-2.0.so.0" in listed.stdout,"target loader closure failed")
    for name in re.findall(r"=>\s+(/[^\s]+)",listed.stdout):
        require(Path(name).resolve(strict=True).is_relative_to(root),"loader escaped package target: "+name)
    args=command+[binary,"--out",evidence/"out","--savedir",evidence/"states"]
    missing=run(args)
    require(missing.returncode!=0 and "Kyuhachi Lite: exact inherited software top lease required" in missing.stdout,
            "unleased native entry did not refuse")
    (evidence/"missing-lease.txt").write_text(missing.stdout)
    fd=os.open("/dev/null",os.O_RDONLY)
    try:
        invalid=run(args,{"BANANA_DRM_LEASE_FD":str(fd)},(fd,))
    finally:os.close(fd)
    require(invalid.returncode!=0 and ("SDL_Init:" in invalid.stdout or "SDL_BANANA_PANELS" in invalid.stdout),
            "stock SDL did not refuse non-DRM inherited descriptor")
    (evidence/"non-drm-lease.txt").write_text(invalid.stdout)
    require(not list((evidence/"states").iterdir()),"native refusal created state data")
    result={"format":"duolite-kyuhachi-package-only-v2","source_sha256":SOURCE_SHA,
            "kyuhachi_sha256":sha(binary),"kyuhachi_bytes":binary.stat().st_size,
            "stock_sdl_sha256":sha(sdl),"notices":NOTICES,
            "native_missing_lease_refused":True,"native_non_drm_lease_refused":True,
            "physical_owner_proven":False,"activation":False}
    (evidence/"package-only.json").write_text(json.dumps(result,indent=2)+"\n")
    print("PASS actual native ARM executable/stock SDL/loader/refusal. No owner qualification.")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("root",type=Path);p.add_argument("evidence",type=Path);p.add_argument("--qemu",required=True)
    a=p.parse_args();verify(a.root,a.evidence,a.qemu)

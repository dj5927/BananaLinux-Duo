#!/usr/bin/env python3
"""Adapt exact published Kyuhachi ARM64 scripts to isolated Buildroot tools."""
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tarfile

RUNTIME = Path("usr/lib/banana/kyuhachix/runtime-0.8.1-duolite")
SOURCE = "kyuhachi-x-0.8.1-linux"
# No OTA donor binaries, games, BIOS, samples, or optional disk audio assets.
ASSETS = ("res/fonts", "res/shaders", "res/overlays")
NOTICES = {'LICENSE': 'LICENSE', 'NOTICE.md': 'NOTICE.md', 'licenses/FluidSynth_AUTHORS.txt': 'FluidSynth_AUTHORS.txt', 'licenses/FluidSynth_LICENSE_LGPL-2.1.txt': 'FluidSynth_LICENSE_LGPL-2.1.txt', 'res/fonts/menu/LICENSE_Galmuri_OFL.md': 'Galmuri-OFL.md', 'res/fonts/menu/OFL_MGalmuri.txt': 'MGalmuri-OFL.txt', 'legacy/work_t52i/shinonome16_LICENSE.txt': 'Shinonome-LICENSE.txt'}


def once(text, old, new):
    if text.count(old) != 1:
        raise SystemExit("Kyuhachi published recipe changed: "+old.splitlines()[0])
    return text.replace(old,new,1)


def adapt(root, staging):
    compile_src = (root/"compile.py").read_text()
    compile_src = once(compile_src,"import subprocess, shutil, re, concurrent.futures, sys",
                       "import os, shlex, subprocess, shutil, re, concurrent.futures, sys")
    compile_src = once(compile_src,"Path('/var/tmp/banana-kyuhachi-050')","Path.cwd()")
    compile_src = once(compile_src,"kh=w/'source'","kh=w/"+repr(SOURCE))
    begin=compile_src.index("for f in ('/usr/include/fluidsynth.h'")
    end=compile_src.index("src=dbx/'src'",begin)
    compile_src=compile_src[:begin]+compile_src[end:]
    compile_src=once(compile_src,"Path('/var/tmp/banana-v20-deps-easypsp/include/SDL2')",
                     "Path(os.environ['KH_STAGING'])/'usr/include/SDL2'")
    compile_src=once(compile_src,"archinc,archinc/'freetype2',",
                     "(sdl.parent), (sdl.parent/'freetype2'),")
    compile_src=once(compile_src,"/usr/share/banana/kyuhachi","/"+str(RUNTIME/"res"))
    compile_src=once(compile_src,"'aarch64-linux-gnu-gcc' if c else 'aarch64-linux-gnu-g++'",
                     "*(shlex.split(os.environ['CC']) if c else shlex.split(os.environ['CXX']))")
    compile_src=once(compile_src,"if f.name == 'xbrz.cpp':",
                     "command += shlex.split(os.environ.get('CFLAGS' if c else 'CXXFLAGS','')) + ['-DBANANA_KYUHACHI_LITE=1']\n if f.name == 'xbrz.cpp':")
    compile_src=once(compile_src,"command.insert(2,'-I'+str(archinc))",
                     "command.insert(2,'-I'+str(sdl.parent))")
    compile_src=once(compile_src,"max_workers=6","max_workers=max(1,int(os.environ['KH_JOBS']))")
    link=(root/"link.py").read_text()
    link=once(link,"from pathlib import Path","from pathlib import Path\nimport os, shlex")
    link=once(link,"Path('/var/tmp/banana-ota076-mali/rgds/root/usr/lib')",
              "Path(os.environ['KH_STAGING'])/'usr/lib'")
    link=once(link,"'aarch64-linux-gnu-nm'","*shlex.split(os.environ['NM'])")
    link=once(link,"'aarch64-linux-gnu-objcopy'","*shlex.split(os.environ['OBJCOPY'])")
    link=once(link,"'aarch64-linux-gnu-g++'","*shlex.split(os.environ['CXX']),*shlex.split(os.environ.get('LDFLAGS',''))")
    link=once(link,"'/usr/lib/aarch64-linux-gnu/libopus.a'","'-lopus'")
    link += "\nif result.returncode or unknown: raise SystemExit(1)\n"
    for name,content in (("compile.duolite.py",compile_src),("link.duolite.py",link)):
        # Validate syntax before writing or compiling anything.
        compile(content,name,"exec")
        (root/name).write_text(content)
    return staging


def extract(root):
    for name in ("dosbox-x-pinned.tar.gz","dosbox-and-build-overlay.tgz"):
        with tarfile.open(root/name,"r:gz") as tar:
            tar.extractall(root,filter="data")
    shutil.copy2(root/"gensei_build_id.h",root/"generated/gensei_build_id.h")


def build(root):
    staging=Path(os.environ["KH_STAGING"])
    if not staging.is_absolute() or not (staging/"usr/include/SDL2/SDL.h").is_file():
        raise SystemExit("Kyuhachi needs the Buildroot target SDL2 development sysroot")
    extract(root)
    from runpy import run_path
    repair_tools=run_path(str(Path(__file__).with_name('kyuhachi-repair-inputs.py')))
    repair_tools['repair'](root, staging)
    guard=Path(__file__).with_name("kyuhachi-lite-source.patch").resolve()
    subprocess.run(["patch","-p1","--batch","--fuzz=0","-i",str(guard)],cwd=root,check=True)

    adapt(root,staging)
    repair_tools['serialize_large_unit'](root)
    for script in ("compile.duolite.py","link.duolite.py"):
        subprocess.run([sys.executable,"-B",script],cwd=root,check=True)


def install(root,target):
    binary=root/"arm-build/hybrid-diagnostic/kyuhachi-x"
    dest=target/RUNTIME
    marker=dest/"trial-ready"
    marker.unlink(missing_ok=True)  # Never advertise a previous incomplete rebuild.
    with binary.open("rb") as elf:
        header=elf.read(64)
    if (len(header)!=64 or header[:7]!=b"\x7fELF\x02\x01\x01" or
            struct.unpack_from("<H",header,16)[0] not in (2,3) or
            struct.unpack_from("<H",header,18)[0]!=183 or
            not struct.unpack_from("<Q",header,24)[0] or
            not struct.unpack_from("<H",header,56)[0]):
        raise SystemExit("Kyuhachi output is not a bootable AArch64 ELF executable")
    for d in (dest,dest/"lib",dest/"licenses"):
        d.mkdir(parents=True,exist_ok=True)
    if b"Kyuhachi Lite: exact inherited software top lease required" not in binary.read_bytes():
        raise SystemExit("Kyuhachi was not built with exact Lite stock SDL entry guard")
    shutil.copy2(binary,dest/"kyuhachi-x")
    (dest/"kyuhachi-x").chmod(0o755)
    for lib in ("libSDL2-2.0.so.0","libfluidsynth.so.3"):
        if not (target/"usr/lib"/lib).exists():
            raise SystemExit("Missing selected Buildroot runtime: "+lib)
        out=dest/"lib"/lib
        out.unlink(missing_ok=True)
        out.symlink_to("/usr/lib/"+lib)
    src=root/SOURCE
    for rel,out in NOTICES.items():
        p=src/rel
        if p.is_symlink() or not p.is_file():raise SystemExit("Invalid notice: "+rel)
        shutil.copy2(p,dest/"licenses"/out)
    for rel in ASSETS:
        for p in (src/rel).rglob("*"):
            if p.is_symlink() or not (p.is_file() or p.is_dir()):
                raise SystemExit("Unexpected asset: "+str(p))
        shutil.copytree(src/rel,dest/rel,dirs_exist_ok=True)
    for lang in ("ko","en","ja"):
        phrase=f"strings_{lang}.txt"
        shutil.copy2(src/"res/strings"/phrase,dest/phrase)
    # Package readiness only; NOT a physical display/input qualification receipt.
    marker.write_text("kyuhachi-duolite-stock-sdl-package-v2\n")


if __name__=="__main__":
    if sys.argv[1:]==["build"]:
        build(Path.cwd())
    elif len(sys.argv)==4 and sys.argv[1]=="install":
        install(Path(sys.argv[2]),Path(sys.argv[3]))
    else:
        raise SystemExit("Expected build or install SOURCE TARGET")

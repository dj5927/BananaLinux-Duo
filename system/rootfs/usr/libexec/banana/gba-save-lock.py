#!/usr/bin/python3
"""Cooperative common GBA SRAM lock; share exact GBADS transaction lock.

Only admitted Lite gpsp/mGBA RA/BananaFront routes, never open a ROM, save,
state or engine. Existing GBADS native writer acquires identical lock itself.
"""
import os,runpy,sys
from pathlib import Path
L=runpy.run_path(str(Path(__file__).with_name("ps1-save-lock.py")))
LOCK=L["GBA_LOCK"]; FD_ENV="BANANA_GBA_SAVE_LOCK_FD"
ROOT=Path("/data")
RA="/usr/libexec/banana/run-retroarch"
BF="/usr/libexec/banana/run-bananafront"
CORES={"gpsp","mgba"}
RECOVERY={".gbads-next.tmp",".gbads-recovery.raw",".gbads-recovery.meta"}
def directory(data):
    # Match the existing GBA save-folder creation, only below an existing,
    # no-symlink data root. No old file is touched or moved.
    fd=L["open_dir"](data)
    try:
        for name in ("saves","gba"):
            try:os.mkdir(name,mode=0o755,dir_fd=fd)
            except FileExistsError:pass
            child=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
            os.close(fd);fd=child
    finally:os.close(fd)
    return data/"saves/gba"
def ensure_no_recovery(d):
    fd=L["open_dir"](d)
    try:
        # Same three unresolved transaction files GBADS itself refuses.
        for name in RECOVERY:
            try:os.stat(name,dir_fd=fd,follow_symlinks=False)
            except FileNotFoundError:continue
            raise ValueError("unresolved GBADS raw save transaction; all recovery bytes preserved")
    finally:os.close(fd)
def acquire(d):
    fd=L["acquire"](d,LOCK)
    try:ensure_no_recovery(d);return fd
    except BaseException:os.close(fd);raise
def verify(d,fd):
    L["verify"](d,fd,LOCK)
    ensure_no_recovery(d)
def cli():
    L["need"](Path("/etc/banana/board").read_text().strip()=="duolite","unadmitted GBA model")
    L["need"](os.environ.get("BANANA_SYSTEM")=="gba","wrong GBA route")
    args=sys.argv[1:]
    if args==["verify"]:
        v=os.environ.get(FD_ENV,"")
        L["need"](v.isascii() and v.isdecimal() and len(v)<=10,"missing inherited GBA lock FD")
        verify(ROOT/"saves/gba",int(v));return
    L["need"](len(args)==4 and args[0]=="acquire","wrong GBA lock launch arguments")
    launcher,core,rom=args[1:]
    L["need"]((launcher==RA and core in CORES) or
              (launcher==BF and core in {"/usr/lib/libretro/"+n+"_libretro.so" for n in CORES}),
              "unqualified GBA lock route")
    L["need"](FD_ENV not in os.environ,"recursive GBA lock acquisition")
    fd=acquire(directory(ROOT))
    try:
        os.environ[FD_ENV]=str(fd)
        os.execv(launcher,[launcher,core,rom])
    finally:os.close(fd)
if __name__=="__main__":
    try:cli()
    except (OSError,ValueError) as e:
        print("GBA shared storage busy or unsafe: "+str(e),file=sys.stderr)
        sys.exit(69)

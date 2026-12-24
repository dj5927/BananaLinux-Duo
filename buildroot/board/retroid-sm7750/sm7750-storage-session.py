#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""SM7750 owner-only storage and menu session contract; not installed or active.

Only PID1 may establish the transient real owner, data and game markers.
This code reads them; it never creates them, mounts or writes a block device.
"""
import argparse
import importlib.util
import os
from pathlib import Path
import stat
import sys

MODELS={"retroid-duo":"42453331","retroid-duo-lite-plus":"42453332"}
ROMS={"gb","gba","gbc","megadrive","nes","ngp","ngpc","pc98","pcengine","pcenginecd","ports","psx","snes","wonderswan","wonderswancolor"}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def marker(name,expected):
    p=Path("/run")/name
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        s=os.fstat(fd)
        need(stat.S_ISREG(s.st_mode) and s.st_uid==s.st_gid==0 and stat.S_IMODE(s.st_mode)==0o444 and
             s.st_dev==Path("/run").stat().st_dev and s.st_size==len(expected),"wrong transient owner marker: "+name)
        need(os.read(fd,len(expected)+1)==expected.encode("ascii"),"mismatched transient owner marker: "+name)
    finally:os.close(fd)
def mountinfo(text):
    entries={}
    for line in text.splitlines():
        left,sep,right=line.partition(" - ")
        if not sep:raise ValueError("invalid mountinfo")
        a,b=left.split(),right.split()
        if len(a)<6 or len(b)<3:raise ValueError("invalid mountinfo row")
        path=a[4]
        if path not in ("/","/data","/run","/tmp"):continue
        need(path not in entries,"ambiguous mount "+path)
        entries[path]={"dev":a[2],"root":a[3],"opts":set(a[5].split(",")),"fs":b[0],"super":set(b[2].split(","))}
    return entries
def mount_contract(entries,mode):
    need(set(entries)=={"/","/data","/run","/tmp"},"missing session mount")
    need(entries["/"]["fs"]=="squashfs" and "ro" in entries["/"]["opts"] and entries["/"]["root"]=="/","root not immutable squashfs")
    for path in ("/run","/tmp"):
        need(entries[path]["fs"]=="tmpfs","not tmpfs: "+path)
    data=entries["/data"]
    need(data["root"]=="/" and "rw" in data["opts"],"data not a distinct writable filesystem")
    if mode=="volatile":
        need(data["fs"]=="tmpfs","explicit volatile mode requires tmpfs")
    elif mode=="persistent":
        need(data["fs"]=="exfat" and {"nodev","nosuid","noexec"}<=data["opts"] and
             data["dev"]!=entries["/"]["dev"],"persistent mode requires restricted external exFAT")
    else:raise ValueError("unknown data mode")
def mmc_pair(root,data):
    def node(dev,part):
        need(dev.count(":")==1 and all(s.isdigit() for s in dev.split(":")),"invalid block identity")
        p=(Path("/sys/dev/block")/dev).resolve(strict=True)
        need((p/"partition").read_text().strip()==str(part),"wrong partition number")
        return p.parent
    rootp=node(root,3);datap=node(data,4)
    need(rootp==datap and (rootp/"device/type").read_text().strip()=="SD","data is not p4 of exact external SD root parent")
    seq=(rootp/"diskseq").read_text().strip()
    need(seq.isdigit() and int(seq)>0,"missing exact disk sequence")
    return seq
def model_and_mounts():
    model=Path("/etc/banana/board").read_text().strip()
    need(model in MODELS,"unknown immutable SM model")
    stamp=MODELS[model]
    ents=mountinfo(Path("/proc/self/mountinfo").read_text())
    need("/run" in ents and ents["/run"]["fs"]=="tmpfs","owner markers not tmpfs")
    marker("banana-sm7750-owner-test",f"sm7750-owner-test-v1 {model} {stamp}-03\n")
    need(Path("/proc/cmdline").read_text()==f"ro banana.sm7750.beta3-owner-test=1 banana.sm7750.board={model} root=PARTUUID={stamp}-03\n","wrong external boot cmdline")
    expected=(b"retroidpocket,duo\0qcom,eliza\0" if model=="retroid-duo" else
              b"retroidpocket,duo-lite-plus\0retroidpocket,duo\0qcom,eliza\0")
    need(Path("/proc/device-tree/compatible").read_bytes()==expected,"wrong exact DT")
    need(Path("/etc/banana/version").read_text().strip()=="0.8.0.41-beta3","wrong Beta3")
    return model,stamp,ents
def verified_mode(mode,require_game=False):
    model,stamp,ents=model_and_mounts()
    mount_contract(ents,mode)
    dev=Path("/data").stat().st_dev
    need(f"{os.major(dev)}:{os.minor(dev)}"==ents["/data"]["dev"],"data mount device mismatch")
    if mode=="persistent":
        seq=mmc_pair(ents["/"]["dev"],ents["/data"]["dev"])
        marker("banana-sm7750-data-mounted",
               f"sm7750-data-mounted-v1 {model} {stamp}-03 {stamp}-04 {ents['/data']['dev']} {seq}\n")
    if require_game:
        marker("banana-sm7750-game-runtime",f"sm7750-game-runtime-v1 {model} {stamp}-03\n")
        marker("banana-sm7750-data-mode",f"sm7750-game-data-v1 {model} {stamp}-03 {mode}\n")
    return model
def storage_admitted():
    """Read-only common save policy eligibility; no false legacy fallback."""
    try:
        _,_,ents=model_and_mounts()
        mode={"tmpfs":"volatile","exfat":"persistent"}[ents["/data"]["fs"]]
        verified_mode(mode,require_game=True)
        return True
    except (KeyError,ValueError,OSError):return False
def load_helper(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    need(spec is not None and spec.loader is not None,"missing immutable helper")
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
def ensure_dirs(root,dirs):
    flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW
    fd=os.open(root,flags)
    try:
        for relative in dirs:
            child=os.dup(fd)
            try:
                for name in relative.split("/"):
                    need(name not in ("",".",".."),"invalid directory contract")
                    try:os.mkdir(name,dir_fd=child)
                    except FileExistsError:pass
                    nxt=os.open(name,flags,dir_fd=child);os.close(child);child=nxt
            finally:os.close(child)
    finally:os.close(fd)
def session(mode):
    need(os.getuid()==os.geteuid()==1000,"session must be unprivileged")
    verified_mode(mode)
    common=load_helper("rom_folder_layout","/usr/libexec/banana/rom-folder-layout.py")
    registry=Path("/etc/banana/systems.conf").read_text()
    folders={folder for _,folder in common.routes(registry) if common.safe_relative(folder)}
    need(folders==ROMS,"common immutable registry folders not equal to reviewed 15-system set")
    ensure_dirs("/data",("banana","banana/logs","roms","saves","states","screenshots","retroarch","bios","store/tiles"))
    need(not common.layout(Path("/data"),registry),"unsafe existing ROM directory")
    env={"PATH":"/usr/sbin:/usr/bin:/sbin:/bin","HOME":"/data","LC_ALL":"C.UTF-8",
         "XDG_RUNTIME_DIR":"/run/banana","BANANA_TOP":"DSI-1","BANANA_BOTTOM":"DSI-2",
         "BANANA_TOP_ROTATION":"270","BANANA_DATA":"/data/banana","BANANA_ROMS":"/data/roms",
         "BANANA_SM7750_DATA_MODE":mode}
    print("SM7750 owner session data mode: "+mode,flush=True)
    os.execve("/usr/bin/banana-ui",["banana-ui"],env)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode",required=True,choices=("volatile","persistent"))
    args=p.parse_args()
    try:session(args.mode)
    except (OSError,KeyError,ValueError) as e:
        print("SM7750 owner session refused: "+str(e),file=sys.stderr);sys.exit(78)

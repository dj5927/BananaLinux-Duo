#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Inspect an actual inert SM common Buildroot target-finalize tree only.

No rootfs generation, no installation, no physical-device access or admission.
All binary identities remain text metadata; the target is not a boot image.
"""
import hashlib,json,os,posixpath,re,runpy,stat,struct,subprocess,sys
from pathlib import Path,PurePosixPath

CORES=frozenset(("banananes","fceumm","gambatte","genesis_plus_gx","gpsp","kairo98",
                 "mednafen_ngp","mednafen_pce_fast","mednafen_wswan","mgba","picodrive",
                 "pcsx_rearmed","snes9x","swanstation"))
REQUIRED_EXPORTS=frozenset(("retro_api_version","retro_init","retro_deinit","retro_run","retro_load_game",
    "retro_unload_game","retro_set_environment","retro_get_system_info","retro_get_system_av_info"))
PROGRAMS=("usr/bin/banana-ui","usr/bin/bananafront","usr/bin/retroarch","usr/bin/banana-activity",
          "usr/bin/banana-randomizer","usr/bin/banana-scrape","usr/bin/banana-sync","usr/bin/banana-bshare",
          "usr/bin/banana-fetch","usr/libexec/sftp-server","usr/sbin/bananad","usr/sbin/banana-panel-tune")
FORBIDDEN=("sbin/init","init","etc/inittab","etc/banana/board","etc/banana/update-enabled",
    "etc/banana/update-family","etc/banana/duolite-ra-vulkan-qualified",
    "run/banana-sm7750-owner-test","run/banana-sm7750-game-runtime","run/banana-sm7750-data-mounted",
    "usr/libexec/banana/emmc-install","usr/libexec/banana/emmc-reinstall",
    "usr/libexec/banana/firstboot","usr/libexec/banana/update","usr/libexec/banana/update-duolite-rgds",
    "usr/libexec/banana/duolite-ota-feed","usr/libexec/banana/run-retroarch","usr/libexec/banana/run-bananafront")
EMPTY_SUBTREES=("lib/firmware","usr/lib/firmware","lib/modules","usr/lib/modules","boot")
def need(ok,msg):
    if not ok:raise ValueError(msg)
def canonical_dir(path):
    p=Path(path).absolute()
    need(p!=Path("/") and p.is_dir() and p.resolve(strict=True)==p and not p.is_symlink(),"unsafe target root")
    return p
def normalize(parts):
    out=[]
    for part in parts:
        if part in ("",".","/"):continue
        if part=="..":
            need(out,"target symlink escape")
            out.pop()
        else:
            need("/" not in part and "\0" not in part,"bad target path")
            out.append(part)
    return out
def resolve_virtual(root,relative):
    # A target absolute symlink describes its future target root, never
    # a path on the host. Bound link traversal and reject root escape.
    p=PurePosixPath(relative);need(not p.is_absolute(),"absolute input")
    pending=normalize(p.parts);resolved=[];links=0
    while pending:
        part=pending.pop(0);candidate=root.joinpath(*resolved,part)
        if candidate.is_symlink():
            links+=1;need(links<=32,"target symlink loop")
            dst=PurePosixPath(os.readlink(candidate))
            pending=normalize(([] if dst.is_absolute() else resolved)+list(dst.parts)+pending);resolved=[]
        else:
            need(candidate.exists(),"missing target path "+relative)
            if pending:need(candidate.is_dir(),"non-directory target path")
            resolved.append(part)
    return root.joinpath(*resolved)
def elf_head(path,core=False):
    with path.open("rb") as f:h=f.read(64)
    need(len(h)==64 and h[:7]==b"\x7fELF\x02\x01\x01","not ELF64 little-endian")
    kind,machine=struct.unpack_from("<HH",h,16)
    need(machine==183 and kind in ((3,) if core else (2,3)),"not expected AArch64 ELF")
    return kind
def dynamic(root,path,core=False):
    r=subprocess.run(["readelf","-W","-l","-d","--dyn-syms",str(path)],text=True,capture_output=True,
                     timeout=20,env={"PATH":"/usr/bin:/bin","LC_ALL":"C"},check=True)
    need(not r.stderr.strip(),"readelf diagnostic "+path.name)
    output=r.stdout
    need(not re.search(r"\((?:RPATH|RUNPATH)\)",output),"unexpected ELF search override "+path.name)
    interps=re.findall(r"\[Requesting program interpreter: ([^]]+)\]",output)
    if core:need(not interps,"core contains interpreter")
    if interps:
        need(len(interps)==1 and interps[0].startswith("/"),"invalid interpreter")
        q=resolve_virtual(root,interps[0].lstrip("/"));elf_head(q)
    deps=sorted(set(re.findall(r"\(NEEDED\).*?\[([^\]]+)\]",output)))
    if core:need(deps,"missing core dynamic dependencies")
    for name in deps:
        need(re.fullmatch(r"[A-Za-z0-9._+-]+",name) is not None,"invalid DT_NEEDED")
        match=None
        for dir in ("lib","usr/lib","lib64","usr/lib64"):
            try:
                q=resolve_virtual(root,dir+"/"+name);elf_head(q);match=q;break
            except (ValueError,OSError):continue
        need(match is not None,"unresolved target DT_NEEDED "+name+" for "+path.name)
    if core:
        exports=set(re.findall(r"\bFUNC\s+(?:GLOBAL|WEAK)\s+DEFAULT\s+[1-9][0-9]*\s+(retro_[A-Za-z0-9_]+)",output))
        need(REQUIRED_EXPORTS<=exports,"missing libretro API exports "+path.name)
    return deps
def identity(root,relative,core=False,executable=False):
    p=resolve_virtual(root,relative)
    need(p==root/relative and p.is_file() and not p.is_symlink(),"unexpected executable alias")
    info=p.stat();need(stat.S_ISREG(info.st_mode) and 4096<=info.st_size<=256<<20 and not info.st_mode&0o6000,"unsafe ELF mode/size")
    if executable:need(info.st_mode&0o111,"program not executable")
    elf_head(p,core)
    deps=dynamic(root,p,core)
    with p.open("rb") as f:h=hashlib.file_digest(f,"sha256").hexdigest()
    return {"path":relative,"bytes":info.st_size,"mode":oct(stat.S_IMODE(info.st_mode)),"sha256":h,"needed":deps}
def guard_tree(root):
    for name in FORBIDDEN:
        need(not os.path.lexists(root/name),"boot/runtime/legacy overlay path present "+name)
    for subtree in EMPTY_SUBTREES:
        p=root/subtree
        if not p.exists() and not p.is_symlink():continue
        resolved=resolve_virtual(root,subtree)
        need(resolved==p and p.is_dir(),"unexpected firmware/boot subtree alias")
        for q in p.rglob("*"):
            need(q.is_dir() and not q.is_symlink(),"nonempty firmware/boot payload "+q.relative_to(root).as_posix())
    # Buildroot target-finalize is not a fakeroot image, so no physical
    # device/special inode, startup hooks, or generated host credentials.
    for current,dirs,files in os.walk(root,followlinks=False):
        for name in dirs+files:
            p=Path(current)/name;mode=p.lstat().st_mode;rel=p.relative_to(root).as_posix()
            need(stat.S_ISDIR(mode) or stat.S_ISREG(mode) or stat.S_ISLNK(mode),"unexpected special node "+rel)
            if rel.startswith("etc/init.d/"):
                need(stat.S_ISDIR(mode) or (stat.S_ISREG(mode) and not mode&0o111),"active startup script "+rel)
            if rel.startswith(("etc/dropbear/","root/.ssh/")):
                need(not stat.S_ISREG(mode),"unexpected credential file "+rel)
def verify_turnip(root,source):
    # This inert target uses the exact Cortex-A53 SM common configuration,
    # not the Lite Cortex-A73 integrated-target manifest policy.
    return runpy.run_path(str(source/"buildroot/board/duolite/vulkan-qualification/verify-turnip-build.py"))["verify"](root,profile="sm7750-common")

def verify(root,source):
    root=canonical_dir(root);source=canonical_dir(source)
    guard_tree(root)
    core_dir=root/"usr/lib/libretro";need(core_dir.is_dir() and not core_dir.is_symlink(),"missing exact core dir")
    actual={p.name for p in core_dir.glob("*_libretro.so")}
    expected={c+"_libretro.so" for c in CORES}
    need(actual==expected,"unexpected core set: "+str(sorted(actual^expected)))
    cores=[identity(root,"usr/lib/libretro/"+c+"_libretro.so",core=True) for c in sorted(CORES)]
    programs=[identity(root,c,executable=True) for c in PROGRAMS]
    q=runpy.run_path(str(source/"buildroot/board/duolite/qualify-systems.py"))
    for c in q["PORTABLE"]:need(q["portable_core_ok"](root,c),"portable core/notice drift "+c)
    need(q["kairo_payload_ok"](root),"Kairo source/notice/core proof missing")
    p=root/q["PCE_ISO"];need(p.is_file() and not p.is_symlink() and p.read_bytes()==q["PCE_ISO_MARK"],"PCE ISO compiled source marker missing")
    t=verify_turnip(root,source)
    strings={"usr/bin/banana-ui":b"SM7750 native transport not yet admitted",
             "usr/bin/bananafront":b"SM7750 game runtime not admitted",
             "usr/bin/retroarch":b"SM7750 Vulkan context denied: model WSI not admitted"}
    for name,value in strings.items():need(value in (root/name).read_bytes(),"missing compile-only model denial "+name)
    for name in ("usr/share/banana/apps/activity/Activity.app","usr/share/banana/apps/randomizer/Randomizer.app",
                 "usr/share/banana/apps/bshare/Bshare.app","usr/share/banana/apps/files/Files.app"):
        p=root/name;need(p.is_file() and not p.is_symlink(),"missing common app tile "+name)
    report={"scope":"inert target-finalize ELF and source-package evidence only; no boot, physical, rights or release approval",
            "core_count":len(cores),"cores":cores,"programs":programs,"turnip":t,
            "model_markers_absent":True,"firmware_boot_payload_absent":True,"owner_runtime_installed":False}
    return report
if __name__=="__main__":
    try:
        need(len(sys.argv)==3,"usage: audit-common-target.py TARGET SOURCE")
        print("SM_COMMON_COMPILE_TARGET "+json.dumps(verify(sys.argv[1],sys.argv[2]),sort_keys=True,separators=(",",":")))
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as e:
        print("REFUSED: "+str(e),file=sys.stderr);sys.exit(1)

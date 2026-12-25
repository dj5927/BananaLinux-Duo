#!/usr/bin/python3
"""Private Lite shared audio compatibility. Only disposable RA config is emitted."""
import argparse, os, re, stat, sys, time
from pathlib import Path

TAG = b"# banana-duolite-shared-owner-test-v1\n"
OWNER = "/run/banana/duolite-shared-audio-owner"
PENDING = "/run/banana/duolite-shared-audio-quiesce"
EXCLUSIVE = "/run/banana/duolite-shared-audio-exclusive"
ROUTE = "/run/banana/asound.conf"
ALLOWED = ("", "default")
DRIVERS = ("", "alsa")
# Exact current AArch64 Lite source library_name values, not UI titles.
# Unreviewed/new core names use direct until their native library_name is known.
CORE_NAMES = {
    "pcsx_rearmed":"PCSX-ReARMed", "swanstation":"SwanStation",
    "mednafen_pce_fast":"Beetle PCE Fast", "mednafen_ngp":"Beetle NeoPop",
    "mednafen_wswan":"Beetle WonderSwan", "genesis_plus_gx":"Genesis Plus GX",
    "picodrive":"PicoDrive", "fceumm":"FCEUmm", "banananes":"FCEUmm",
    "kairo98":"Kairo98", "mgba":"mGBA", "gpsp":"gpSP",
    "gambatte":"Gambatte", "snes9x":"Snes9x", "fbneo":"FinalBurn Neo",
}

def at(root, path):
    p = Path(path)
    if not p.is_absolute() or ".." in p.parts:
        raise ValueError("noncanonical path")
    return root / str(p).lstrip("/")

def small(root, path, limit=1 << 20):
    p = at(root, path)
    if not stat.S_ISREG(p.lstat().st_mode) or p.resolve(strict=True) != p:
        raise ValueError("not a canonical regular config")
    # A file replaced with a FIFO between the lstat and open cannot block.
    fd = os.open(p, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        s = os.fstat(fd)
        if not stat.S_ISREG(s.st_mode) or s.st_size > limit:
            raise ValueError("not a bounded regular config")
        with os.fdopen(os.dup(fd), "rb") as f:
            data = f.read(limit + 1)
        if len(data) > limit:
            raise ValueError("oversize")
        return data
    finally:
        os.close(fd)

def exact(root, path, text, owner=0):
    try:
        p = at(root, path)
        s = p.lstat()
        return s.st_uid == owner and s.st_gid == owner and stat.S_IMODE(s.st_mode) == 0o644 and small(root, path, 128) == text
    except (OSError, ValueError):
        return False

def exists(root, path):
    return os.path.lexists(at(root, path))

def eligible(root, owner=0, readonly=True, transport=False):
    # Actual Q6ASM dmix is retired; only isolated fixture can exercise
    # the dormant shared-route contract without touching target hardware.
    return (transport and (not readonly or os.statvfs(root).f_flag & os.ST_RDONLY) and
            exact(root,"/etc/banana/board",b"duolite\n",owner) and
            exact(root,"/etc/banana/owner-local-test-only",b"duolite-owner-local-sd-test-not-ota-v1.0\n",owner) and
            exact(root,"/etc/banana/duolite-owner-shared-audio-test",b"duolite-shared-audio-owner-test-v1\n",owner) and
            not exists(root,"/etc/banana/update-enabled"))

def shared_identity(data):
    eq_header=b'pcm_type.banana_eq { lib "/usr/lib/alsa-lib/libasound_module_pcm_banana_eq.so" }\n'
    eq=data.startswith(eq_header)
    offset=len(eq_header) if eq else 0
    if data.count(TAG)!=1 or data[offset:offset+len(TAG)]!=TAG:return None
    pos=offset+len(TAG)
    m=re.match(rb'pcm\.banana_lite_shared \{ type dmix ipc_key ([0-9]+) ipc_key_add_uid true ipc_perm 0600 slave \{ pcm "hw:([0-9]+),([01])" format S16_LE channels 2 rate 48000 period_size 960 buffer_size 2880 \} \}\n',data[pos:])
    if not m:return None
    key,card,dev=map(int,m.groups())
    if card>255 or key!=0x42410000+card*2+dev or (eq and dev!=0):return None
    playback=(b'{ type plug slave { pcm { type banana_eq slave.pcm "banana_lite_shared" } format S16_LE channels 2 rate 48000 } }'
              if eq else b'{ type plug slave { pcm "banana_lite_shared" format S16_LE channels 2 rate 48000 } }')
    rest=(b"pcm.!default { type asym playback.pcm "+playback+
          f' capture.pcm {{ type plug route_policy copy slave {{ pcm "hw:{card},2" format S16_LE channels 1 rate 48000 }} }} }}\nctl.!default {{ type hw card {card} }}\n'.encode())
    return (card,dev) if data[pos+m.end():]==rest else None

def route(root):
    try:
        data=small(root,ROUTE,1024)
    except (OSError,ValueError):
        return "pending"
    if exists(root,PENDING) or not data or b'playback.pcm "null"' in data:
        return "pending"
    if TAG in data:
        return "shared" if shared_identity(data) is not None else "pending"
    return "direct"

def hardware_live(root):
    try:
        identity=shared_identity(small(root,ROUTE,1024))
        if identity is None:return False
        card,dev=identity
        base=f"/proc/asound/card{card}/pcm{dev}p/sub0/"
        status=small(root,base+"status",2048)
        hw=small(root,base+"hw_params",2048)
        return status.startswith(b"state: RUNNING\n") and all(x in hw.splitlines() for x in
            (b"access: MMAP_INTERLEAVED",b"format: S16_LE",b"channels: 2",b"period_size: 960",b"buffer_size: 2880")) and any(x.startswith(b"rate: 48000 (") for x in hw.splitlines())
    except (OSError,ValueError):
        return False

def retained(root, owner=0):
    try:
        p=at(root,OWNER);s=p.lstat()
        if s.st_uid!=owner or s.st_gid!=owner or stat.S_IMODE(s.st_mode)!=0o644:
            return False
        token=small(root,OWNER,128).decode("ascii").strip().split()
        if len(token)!=2 or not all(x.isdecimal() for x in token):
            return False
        pid,start=map(int,token)
        if pid<1 or start<1:return False
        proc=at(root,f"/proc/{pid}/stat").read_text()
        return int(proc.rsplit(")",1)[1].split()[19])==start
    except (OSError,ValueError,IndexError):
        return False

def approved_config_path(path):
    s=str(path)
    return s=="/data/retroarch" or s.startswith("/data/retroarch/") or s.startswith("/run/banana/")

def values(root,path):
    if not approved_config_path(Path(path)):
        raise ValueError("outside known RA config scope")
    data=small(root,path).decode("utf-8")
    result={}
    for line in data.splitlines():
        if re.match(r"^\s*#include(?:\s|$)",line):
            raise ValueError("unreviewed config include")
        if not re.match(r"^\s*(?:audio_device|audio_driver|rgui_config_directory|config_directory)\b",line):
            continue
        m=re.fullmatch(r'\s*(audio_device|audio_driver|rgui_config_directory|config_directory)\s*=\s*(?:"([^"]*)"|([^\s#]+))\s*(?:#.*)?',line)
        if not m:raise ValueError("unrecognized audio config")
        result[m[1]]=m[2] if m[2] is not None else m[3]
    return result

def custom(root, files, core="", rom=""):
    combined={}
    first=None
    try:
        for name in files:
            if not name:continue
            if first is None:first=Path(name)
            v=values(root,name)
            if v.get("audio_device","") not in ALLOWED or v.get("audio_driver","") not in DRIVERS:
                return True
            combined.update(v)
        if not core and not rom:return False # standalone RA menu: no loaded core override
        title=CORE_NAMES.get(core)
        content=Path(rom)
        # RA v1.22.2 config_load_override uses library_name, parent dirname
        # and the truncated last extension. Archive inner paths/playlists
        # can change RARCH_PATH_BASENAME; deliberately use direct for them.
        if not title or not rom or not content.is_absolute() or ".." in content.parts or "#" in rom or "\\" in rom or content.suffix.lower() in (".zip",".7z",".m3u"):
            return True
        if not content.suffix or not content.stem or not content.parent.name:return True
        folder=combined.get("rgui_config_directory","")
        # file_path_special.c: if no directory_menu_config, use current
        # configuration file's parent, not an invented config/ subfolder.
        if not folder:
            if first is None:return True
            folder=str(first.parent)
        if folder.startswith("~/"):folder="/data/retroarch/"+folder[2:]
        cfg=Path(folder)
        if not approved_config_path(cfg):return True
        for directory in (at(root,str(cfg)),at(root,str(cfg/title))):
            try: st=directory.lstat()
            except FileNotFoundError:return False
            if not stat.S_ISDIR(st.st_mode) or directory.resolve(strict=True)!=directory:return True
        # configuration.c::config_load_override checks exactly these three
        # paths, in core/content-directory/game precedence. Inspect only
        # those files, never unrelated collections or symlinked candidates.
        names=(title,content.parent.name,content.stem)
        for name in dict.fromkeys(names):
            candidate=cfg/title/(name+".cfg")
            try:at(root,str(candidate)).lstat()
            except FileNotFoundError:continue
            v=values(root,str(candidate))
            if v.get("audio_device","") not in ALLOWED or v.get("audio_driver","") not in DRIVERS:return True
    except (OSError,ValueError,UnicodeError):
        return True
    return False

def direct(root,owner=0,timeout=3.5):
    p=at(root,EXCLUSIVE)
    try:
        fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_CLOEXEC|os.O_NOFOLLOW,0o644)
        os.close(fd)
    except FileExistsError:
        s=p.lstat()
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=owner:return False
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        if route(root)=="direct" and not exists(root,OWNER) and not exists(root,PENDING):return True
        time.sleep(.025)
    return False

def preflight(root,files,owner=0,core="",rom=""):
    state=route(root)
    if state=="direct":return "direct"
    if state=="shared" and retained(root,owner) and hardware_live(root) and not custom(root,files,core,rom):
        return "shared"
    if direct(root,owner):
        print("RetroArch: private shared audio unavailable/custom; preserved ordinary direct route",file=sys.stderr)
        return "direct"
    raise ValueError("private shared audio direct handoff not acknowledged")

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("phase",choices=("preflight","append"))
    ap.add_argument("--config",action="append",default=[])
    ap.add_argument("--append-list",default="")
    ap.add_argument("--core",default="")
    ap.add_argument("--rom",default="")
    a=ap.parse_args();root=Path("/")
    files=a.config+[x for x in a.append_list.split("|") if x]
    try:
        if not eligible(root):
            if route(root)!="direct":
                raise ValueError("Q6ASM dmix retired; ordinary direct route not yet published")
            if a.phase=="preflight":print("direct")
            return 0
        if a.phase=="preflight":
            print(preflight(root,files,core=a.core,rom=a.rom))
        elif route(root)=="shared" and retained(root) and hardware_live(root) and not custom(root,files,a.core,a.rom):
            # Board-owned last append for this test only. No saved cfg edit.
            print('audio_driver = "alsa"\naudio_device = "default"')
            print("RetroArch: owner-private shared test uses disposable ALSA default",file=sys.stderr)
        elif route(root)!="direct":
            if not direct(root):
                raise ValueError("private shared audio route changed before launch")
            print("RetroArch: custom/changed audio route preserved in ordinary direct mode",file=sys.stderr)
        return 0
    except (OSError,ValueError) as e:
        print("RetroArch: "+str(e),file=sys.stderr)
        return 69

if __name__=="__main__":
    sys.exit(main())

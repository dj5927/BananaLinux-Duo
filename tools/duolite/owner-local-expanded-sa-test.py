#!/usr/bin/env python3
"""Additional exact owner-local test deltas atop reviewed three-SA derivative.

Manifest + separate independent approval are mandatory. No broad root copy,
runtime qualification, public OTA activation, or publication. All bytes are
assembled from the original sealed/reconstructed root and positive inventory.
"""
import hashlib,os,re,runpy,stat,subprocess
from pathlib import Path,PurePosixPath
HERE=Path(__file__).resolve().parent
SA=runpy.run_path(str(HERE/"owner-local-sa-test.py"))
B=SA["B"];R=SA["R"];need=R.require
FORMAT="duolite-private-expanded-test-component-delta-v2"
REVIEW="duolite-private-expanded-test-review-v2"
SCOPE="owner-local expendable SD expanded physical test only; no runtime qualification, public OTA activation or redistribution"
GROUPS={"gbads","duckstation","ppsspp","armsx2","saturn","superdrastic","fbneo","flycast","qt6","weston-headless","qt-widget-bridge","frontend-latency","private-ota-runtime","bananads-native","pce-native","pc98-profile"}
QT_WIDGET_MARKER="etc/banana/duolite-private-qt-widget-test"
QT_WIDGET_BYTES=b"duolite-private-qt-widget-test-v1\n"
QT_QPA="usr/lib/qt6/plugins/platforms/libqwayland.so"
QT_ALIASES={"usr/lib/libQt6"+m+".so.6":"libQt6"+m+".so.6.12.1" for m in
 ("Concurrent","Core","DBus","Gui","Multimedia","MultimediaWidgets","Network","OpenGL","OpenGLWidgets","ShaderTools","WaylandClient","Widgets","WlShellIntegration")}
QT_SHARED_ALIASES={"usr/lib/libwayland-client.so.0":"libwayland-client.so.0.25.0",
 "usr/lib/libwayland-server.so.0":"libwayland-server.so.0.25.0","usr/lib/libxkbcommon.so.0":"libxkbcommon.so.0.9.2"}
WESTON_ALIASES={"usr/lib/libcairo.so.2":"libcairo.so.2.11804.4","usr/lib/libevdev.so.2":"libevdev.so.2.3.0",
 "usr/lib/libinput.so.10":"libinput.so.10.13.0","usr/lib/libweston-14.so.0":"libweston-14.so.0.0.2",
 "usr/lib/weston/libexec_weston.so.0":"libexec_weston.so.0.0.0"}
def alias_leaves(rows):
    return {str(PurePosixPath(path).parent/target) for path,target in rows.items()}
WESTON_ELFS=alias_leaves(WESTON_ALIASES)|{"usr/bin/weston","usr/lib/libweston-14/headless-backend.so","usr/lib/weston/kiosk-shell.so"}
WESTON_EXACT=set(WESTON_ALIASES)|WESTON_ELFS
BRIDGE_ELFS={"usr/lib/weston/banana-parent-capture.so","usr/libexec/banana/qt-weston-capture-peer","usr/libexec/banana/qt-widget-diagnostic"}
WESTON_RPATH={"usr/bin/weston":[("RPATH","/usr/lib/weston")],"usr/lib/weston/kiosk-shell.so":[("RPATH","$ORIGIN")]}
QT_REQUIRED=set(QT_ALIASES)|set(QT_SHARED_ALIASES)|alias_leaves(QT_ALIASES)|alias_leaves(QT_SHARED_ALIASES)|{QT_QPA}
MARKERS={
 QT_WIDGET_MARKER:("qt-widget-bridge",QT_WIDGET_BYTES),
 "etc/banana/duolite-gbads-owner-test":("gbads",b"duolite-gbads-owner-test-v1\n"),
 "etc/banana/duolite-duck-owner-test":("duckstation",b"duolite-duck-owner-test-v1\n"),
 "etc/banana/owner-gpu-test":("ppsspp",b"duolite-owner-gpu-test-v1\n"),
 "etc/banana/duolite-pirry-owner-test":("saturn",b"duolite-pirry-owner-test-v1\n"),
 "etc/banana/duolite-flycast-sa-owner-test":("flycast",b"duolite-easycast-sa-top-owner-test-v1\n"),
 "etc/banana/duolite-superdrastic-owner-test":("superdrastic",b"duolite-superdrastic-owner-test-v1\n"),
 "etc/banana/duolite-owner-shared-audio-test":("frontend-latency",b"duolite-shared-audio-owner-test-v1\n"),
}
EXACT={
 "gbads":{"usr/lib/banana/gbads/lite/gba-ds","usr/libexec/banana/run-gbads-lite","usr/libexec/banana/gbads-native-owner-test.py",
          "usr/lib/libSDL2-2.0.so.0.3200.10"},
 "duckstation":{"usr/libexec/banana/run-duckstation-lite-test"},
 "ppsspp":{"usr/libexec/banana/run-owner-ppsspp"},
 "armsx2":{"usr/libexec/banana/run-owner-armsx2"},
 "saturn":{"usr/libexec/banana/run-pirry-owner-test","usr/libexec/banana/pirry-owner-test-supervisor.py"},
 "superdrastic":{"usr/libexec/banana/run-superdrastic-lite-test"},
 "fbneo":{"usr/lib/libretro/fbneo_libretro.so","usr/share/banana/fbneo/hiscore.dat"},
 "flycast":{"usr/libexec/banana/run-owner-flycast","usr/libexec/banana/flycast-owner-storage.py","usr/lib/banana/owner-easycast-test/flycast","usr/lib/banana/owner-easycast-test/libSDL2-2.0.so.0"},
 "weston-headless":WESTON_EXACT,
 "qt-widget-bridge":BRIDGE_ELFS,
 "private-ota-runtime":{"usr/bin/openssl","usr/libexec/banana/update-duolite-rgds","usr/libexec/banana/duolite-private-ota-policy"},
 "bananads-native":{"usr/bin/bananads"},
 "pce-native":{"usr/lib/libretro/mednafen_pce_fast_libretro.so"},
 "pc98-profile":{"usr/libexec/banana/sa-settings-kyuhachi.py"},
 "frontend-latency":{"usr/bin/bananafront","usr/sbin/bananad","usr/libexec/banana/run-retroarch","usr/libexec/banana/run-bananafront","usr/libexec/banana/duolite-shared-ra-audio.py",
     "usr/libexec/banana/bf-owner-test.py","etc/banana/duolite-owner-bf-test.json","usr/libexec/banana/duolite-audio-evidence"},
}
PREFIX={
 "duckstation":("usr/lib/banana/duckstation/owner-test/","usr/share/banana/duckstation/owner-test/"),
 "ppsspp":("usr/lib/banana/owner-gpu-test/ppsspp/","usr/share/licenses/ppsspp/"),
 "armsx2":("usr/lib/banana/owner-gpu-test/armsx2/","usr/share/licenses/armsx2/"),
 "saturn":("usr/lib/banana/owner-saturn-test/","usr/share/banana/pirry/"),
 "superdrastic":("usr/lib/banana/superdrastic/","usr/lib/banana/owner-superdrastic-test/","usr/share/banana/superdrastic/"),
 "fbneo":("usr/share/licenses/fbneo/",),
}
EXACT["ppsspp"]|={"usr/lib/banana/owner-gpu-test/libSDL3.so.0","usr/lib/banana/owner-gpu-test/ppsspp-owner-manifest.json"}
EXACT["armsx2"].add("usr/lib/banana/owner-gpu-test/armsx2-owner-manifest.json")
FLYCAST_NOTICES={"usr/lib/banana/owner-easycast-test/licenses/"+p for p in
 ("Flycast-GPL-2.0.txt","NOTICES-MANIFEST.json","SOURCE-NOTICE.txt","THIRD-PARTY-NOTICES.txt")}
EXACT["flycast"]|=FLYCAST_NOTICES
DUCK_RESOURCES={"usr/lib/banana/duckstation/owner-test/resources/"+p for p in
  ("fonts/Roboto-Regular.ttf","fonts/RobotoMono-Medium.ttf","fonts/fa-solid-900.ttf","fonts/LICENSE.txt","images/placeholder.png","gamecontrollerdb.txt")}
SUPER_PAYLOAD={"usr/lib/banana/superdrastic/owner-test/"+p for p in
  ("drastic","libsuperdrastic-owner-test.so","LICENSE.pdf","LICENSE.txt","config/drastic.cfg","system/drastic_bios_arm7.bin","system/drastic_bios_arm9.bin","system/drastic_bios_readme.txt")}
EXACT["duckstation"]|=DUCK_RESOURCES|{"usr/lib/banana/duckstation/owner-test/duckstation-nogui"}
EXACT["superdrastic"]|=SUPER_PAYLOAD
PREFIX.pop("duckstation",None)
PREFIX.pop("superdrastic",None)

# Qt closure must come from separately reviewed actual target package receipts.
# No overlay of the kernel, firmware, boot services, Banana scripts/runtime,
# emulation cores, or generic /etc from that package group.
QT_DATA_PREFIX=("usr/share/qt6/","usr/share/qt/","usr/share/licenses/","usr/share/doc/","usr/share/vulkan/",
                "usr/share/wayland/","usr/share/wayland-protocols/","usr/share/X11/xkb/",
                "usr/share/fontconfig/","etc/fonts/","usr/share/glvnd/egl_vendor.d/")
QT_EXCLUDED_PREFIX=("usr/lib/banana/","usr/lib/libretro/","usr/lib/firmware/","usr/lib/modules/","usr/lib/systemd/","usr/lib/udev/",
                    "usr/lib/kernel/","usr/libexec/banana/")
QT_TOOLS={"usr/bin/qtpaths6","usr/bin/qtpaths","usr/bin/vulkaninfo","usr/bin/wayland-info","usr/bin/ffmpeg","usr/bin/ffprobe","usr/bin/ffplay"}
def authorized(group,path):
    if path in MARKERS:return MARKERS[path][0]==group
    if path=="etc/banana/update-enabled" or path in SA["COMPONENTS"] or path in (SA["REGISTRY"],SA["WITHHELD"],SA["GPU_MARK"],SA["MARK"],SA["KYU_MARK"],B["OLD"],B["NEW"]):return False
    if group=="qt6":
        if path.startswith(QT_EXCLUDED_PREFIX) or path in WESTON_EXACT or path in BRIDGE_ELFS:return False
        if path.startswith(("usr/lib/qt6/plugins/platforms/","usr/lib/qt/plugins/platforms/","usr/plugins/platforms/")):return path==QT_QPA
        if path in EXACT["gbads"] or re.fullmatch(r"usr/lib/(?:ld-linux[^/]*|libc\.so[^/]*|libstdc\+\+\.so[^/]*|libgcc_s\.so[^/]*)",path):return False
        lib=path.startswith(("usr/lib/qt6/","usr/lib/qt/","usr/lib/dri/","usr/lib/egl/","usr/lib/gbm/","usr/lib/vulkan/")) or re.fullmatch(r"usr/lib/lib[A-Za-z0-9_+.-]+\.so(?:\.[A-Za-z0-9_+.-]+)?",path)
        return path.startswith(QT_DATA_PREFIX) or path in QT_TOOLS or bool(lib)
    return path in EXACT.get(group,set()) or path.startswith(PREFIX.get(group,()))
def safe_name(path):
    need(isinstance(path,str) and len(path)<=512 and R.canonical(path)==path and
         re.fullmatch(r"[A-Za-z0-9_+./()@ -]+",path) and not any(x.startswith(".") for x in path.split("/")),"unsafe positive path")
    return path
def safe_link(path,target):
    need(isinstance(target,str) and 1<=len(target)<=512 and not target.startswith("/") and
         re.fullmatch(r"[A-Za-z0-9_+./()@ -]+",target),"unsafe new target link")
    out=list(PurePosixPath(path).parent.parts)
    for part in target.split("/"):
        need(part not in ("","."),"noncanonical target link")
        if part=="..":need(bool(out),"link escapes root");out.pop()
        else:need(not part.startswith("."),"unsafe link component");out.append(part)
    return safe_name("/".join(out))
def encode_path(path):return path.replace("\\","\\\\").replace(" ","\\ ").encode()
def file_info(path):
    return {"kind":"file","mode":stat.S_IMODE(path.lstat().st_mode),"bytes":path.stat().st_size,"sha256":R.digest(path)}
def row_info(pf,path):
    r=pf.entries.get(path)
    if r is None:return None
    need(r[0] in ("R","S") and r[3:5]==(0,0),"not ordinary root-owned component "+path)
    if r[0]=="S":return {"kind":"symlink","mode":r[2],"target":r[5]}
    need(r[7]==0,"sparse component not supported")
    return {"kind":"file","mode":r[2],"bytes":r[5],"sha256":pf.file_hash(path)}
def valid_info(path,v):
    need(type(v)is dict,"invalid component record "+path)
    if v.get("kind")=="file":
        need(set(v)=={"kind","mode","bytes","sha256"} and type(v["mode"])is int and v["mode"] in ((0o444,) if path==QT_WIDGET_MARKER else (0o644,0o755)) and
             R.integer(v["bytes"],0,256<<20) and R.hexhash(v["sha256"]),"invalid regular record "+path)
    else:
        need(set(v)=={"kind","mode","target"} and v["kind"]=="symlink" and type(v["mode"])is int and v["mode"]==0o777,"invalid symlink record "+path)
        safe_link(path,v["target"])
def verify_elf(path,group,logical_path=None):
    with path.open("rb") as f:magic=f.read(4)
    if magic!=b"\x7fELF":return False
    txt=subprocess.check_output(["/usr/bin/readelf","-hW","-lW","-dW",str(path)],text=True,timeout=60)
    need(re.search(r"Class:\s+ELF64",txt) and re.search(r"Machine:\s+AArch64",txt) and re.search(r"Type:\s+(?:EXEC|DYN)",txt),"foreign/invalid target ELF")
    interp=re.findall(r"Requesting program interpreter:\s*([^\]]+)\]",txt)
    need(not interp or interp==["/lib/ld-linux-aarch64.so.1"],"foreign target interpreter")
    rpaths=re.findall(r"\((RPATH|RUNPATH)\).*?\[([^\]]*)\]",txt)
    expected=WESTON_RPATH.get(logical_path,[]) if group=="weston-headless" else []
    need(rpaths==expected,"unexpected runtime search path; only exact reviewed stock Weston paths are allowed")
    return True
REQUIRED={
 "gbads":{"usr/lib/banana/gbads/lite/gba-ds","usr/libexec/banana/run-gbads-lite","usr/libexec/banana/gbads-native-owner-test.py","usr/lib/libSDL2-2.0.so.0.3200.10"},
 "duckstation":{"usr/lib/banana/duckstation/owner-test/duckstation-nogui","usr/libexec/banana/run-duckstation-lite-test"},
 "ppsspp":{"usr/lib/banana/owner-gpu-test/ppsspp/PPSSPPSDL","usr/lib/banana/owner-gpu-test/libSDL3.so.0","usr/libexec/banana/run-owner-ppsspp","usr/lib/banana/owner-gpu-test/ppsspp-owner-manifest.json"},
 "armsx2":{"usr/lib/banana/owner-gpu-test/armsx2/armsx2-sdl","usr/lib/banana/owner-gpu-test/armsx2/armsx2-presenter","usr/libexec/banana/run-owner-armsx2","usr/lib/banana/owner-gpu-test/armsx2-owner-manifest.json"},
 "saturn":{"usr/lib/banana/owner-saturn-test/yabasanshiro","usr/lib/banana/owner-saturn-test/libSDL2-2.0.so.0","usr/libexec/banana/run-pirry-owner-test","usr/libexec/banana/pirry-owner-test-supervisor.py","usr/share/banana/pirry/fonts/Roboto-Regular.ttf","usr/share/banana/pirry/fonts/Roboto-Bold.ttf","usr/share/banana/pirry/fonts/entypo.ttf"},
 "superdrastic":{"usr/libexec/banana/run-superdrastic-lite-test"},
 "fbneo":{"usr/lib/libretro/fbneo_libretro.so","usr/share/banana/fbneo/hiscore.dat"},
 "flycast":{"usr/libexec/banana/run-owner-flycast","usr/libexec/banana/flycast-owner-storage.py","usr/lib/banana/owner-easycast-test/flycast","usr/lib/banana/owner-easycast-test/libSDL2-2.0.so.0"},
 "qt6":QT_REQUIRED,
 "weston-headless":WESTON_EXACT,
 "qt-widget-bridge":BRIDGE_ELFS,
 "private-ota-runtime":set(EXACT["private-ota-runtime"]),
 "bananads-native":set(EXACT["bananads-native"]),
 "pce-native":set(EXACT["pce-native"]),
 "pc98-profile":set(EXACT["pc98-profile"]),
 "frontend-latency":{"usr/bin/bananafront","usr/sbin/bananad","usr/libexec/banana/run-retroarch","usr/libexec/banana/run-bananafront","usr/libexec/banana/duolite-shared-ra-audio.py","usr/libexec/banana/bf-owner-test.py","etc/banana/duolite-owner-bf-test.json"}
}
REQUIRED["duckstation"]|=DUCK_RESOURCES
REQUIRED["superdrastic"]|=SUPER_PAYLOAD
REQUIRED["flycast"]|=FLYCAST_NOTICES
for path,(group,_) in MARKERS.items():
    if path!=QT_WIDGET_MARKER:REQUIRED[group].add(path)
ELF_REQUIRED={
 "usr/lib/banana/gbads/lite/gba-ds","usr/lib/libSDL2-2.0.so.0.3200.10",
 "usr/lib/banana/duckstation/owner-test/duckstation-nogui",
 "usr/lib/banana/owner-gpu-test/ppsspp/PPSSPPSDL","usr/lib/banana/owner-gpu-test/libSDL3.so.0",
 "usr/lib/banana/owner-gpu-test/armsx2/armsx2-sdl","usr/lib/banana/owner-gpu-test/armsx2/armsx2-presenter",
 "usr/lib/banana/owner-saturn-test/yabasanshiro","usr/lib/banana/owner-saturn-test/libSDL2-2.0.so.0",
 "usr/lib/banana/owner-easycast-test/flycast","usr/lib/banana/owner-easycast-test/libSDL2-2.0.so.0",
 "usr/lib/libretro/fbneo_libretro.so","usr/bin/bananafront","usr/sbin/bananad","usr/bin/openssl",
 "usr/bin/bananads","usr/lib/libretro/mednafen_pce_fast_libretro.so",
 "usr/lib/banana/superdrastic/owner-test/drastic","usr/lib/banana/superdrastic/owner-test/libsuperdrastic-owner-test.so"
}
ELF_REQUIRED|=WESTON_ELFS|BRIDGE_ELFS
SCRIPT_REQUIRED={p for group in REQUIRED.values() for p in group if p.startswith("usr/libexec/banana/") and p not in ELF_REQUIRED}
def widget_state(state):
    need(type(state)is dict and set(state)=={"enabled","probe_sha256","candidate_sha256"} and type(state["enabled"])is bool,
         "missing explicit Qt Widget activation state")
    if state["enabled"]:
        need(R.hexhash(state["probe_sha256"]) and R.hexhash(state["candidate_sha256"]),"Qt Widget requires exact positive nondevice proof and its packed candidate")
    else:need(state["probe_sha256"] is None and state["candidate_sha256"] is None,"inert Qt Widget must not claim a positive proof")
    return state
def load(w,base_components_sha,manifest,payload):
    need(type(manifest)is dict and set(manifest)=={"format","scope","base_source","base_clean","base_components_sha256","groups","components","directories","qt_widget"} and
         manifest["format"]==FORMAT and manifest["scope"]==SCOPE and manifest["base_source"]==w["source"] and manifest["base_clean"]==w["clean"] and
         manifest["base_components_sha256"]==base_components_sha and R.hexhash(base_components_sha),"expanded manifest not exact base")
    groups=manifest["groups"];rows=manifest["components"];dirs=manifest["directories"];state=widget_state(manifest["qt_widget"])
    need(type(groups)is dict and set(groups)==GROUPS and type(rows)is dict and 1<=len(rows)<=8192 and type(dirs)is list and len(dirs)==len(set(dirs)),"incomplete expanded source groups/inventory")
    need((QT_WIDGET_MARKER in rows)==state["enabled"],"Qt Widget marker/probe activation disagreement")
    for group,rec in groups.items():
        need(type(rec)is dict and set(rec)=={"source_commits","receipt_sha256"} and R.hexhash(rec["receipt_sha256"]) and
             type(rec["source_commits"])is list and rec["source_commits"] and len(rec["source_commits"])==len(set(rec["source_commits"])) and
             all(isinstance(s,str) and re.fullmatch(r"[0-9a-f]{40}",s) for s in rec["source_commits"]),"missing exact group source/review "+group)
    for d in dirs:safe_name(d)
    payload=Path(payload)
    need(payload.is_absolute() and payload.is_dir() and payload.resolve(strict=True)==payload,"noncanonical expanded payload root")
    total=0;local={};by_group={g:set() for g in GROUPS}
    for path,row in rows.items():
        safe_name(path)
        need(type(row)is dict and set(row)=={"group","before","after"} and row["group"] in GROUPS and authorized(row["group"],path),"path outside expanded private group "+path)
        before,after=row["before"],row["after"]
        valid_info(path,after)
        exact_alias=(QT_ALIASES|QT_SHARED_ALIASES|WESTON_ALIASES).get(path)
        if exact_alias is not None:
            need(after["kind"]=="symlink" and after["target"]==exact_alias,"unexpected pinned Qt/Weston SONAME alias "+path)
        if path==QT_WIDGET_MARKER:
            need(before is None and after["kind"]=="file" and after["mode"]==0o444,"immutable Qt Widget marker must be a new 0444 file")
        if path=="usr/libexec/banana/flycast-owner-storage.py" or path in FLYCAST_NOTICES:
            need(after["kind"]=="file" and after["mode"]==0o644,"private Flycast helper/notice must be a non-executable exact file")
        if before is not None:
            valid_info(path,before)
            need(before["kind"]==after["kind"] and before["mode"]==after["mode"] and before!=after,"unexpected inode kind/mode replacement "+path)
        f=payload/path
        need(f.parent.resolve(strict=True)==f.parent,"unsafe local payload ancestor")
        if after["kind"]=="file":
            f=R.regular(f)
            need(f.stat().st_nlink==1 and file_info(f)==after,"expanded regular bytes/mode mismatch "+path)
            is_elf=verify_elf(f,row["group"],path)
            if path in ELF_REQUIRED or row["group"]=="qt6" and re.search(r"\.so(?:\.|$)",path):
                need(is_elf,"missing actual native ELF "+path)
            if path in SCRIPT_REQUIRED:
                with f.open("rb") as stream:need(stream.read(2)==b"#!","not a launcher/source script "+path)
            total+=after["bytes"]
            if path in MARKERS:need(before is None and f.read_bytes()==MARKERS[path][1],"private exact marker mismatch")
        else:
            need(row["group"] in ("qt6","weston-headless") and f.is_symlink() and stat.S_IMODE(f.lstat().st_mode)==0o777 and os.readlink(f)==after["target"] and
                 authorized(row["group"],safe_link(path,after["target"])),"expanded local link mismatch "+path)
        by_group[row["group"]].add(path);local[path]={"row":row,"file":f}
    need(1<=total<=768<<20,"expanded payload byte budget exceeded")
    for group,required in REQUIRED.items():need(required<=by_group[group],"missing exact required group files "+group)
    # All staging directories and paths must be accounted for. Never follow a link.
    observed=set();observed_dirs=set()
    for root,ds,fs in os.walk(payload,followlinks=False):
        for n in ds+fs:
            p=Path(root)/n;rel=p.relative_to(payload).as_posix()
            if p.is_symlink() or p.is_file():observed.add(rel)
            else:need(p.is_dir(),"unexpected staging inode");observed_dirs.add(rel)
    need(observed==set(rows) and observed_dirs=={x for p in rows for x in R.parent_paths(p) if x!="/"},"extra expanded payload inode")
    return local,total
def expected_review(w,base_components_sha,expanded_sha,manifest):
    need(R.hexhash(base_components_sha) and R.hexhash(expanded_sha),"missing exact review SHA")
    return {"format":REVIEW,"scope":SCOPE,"source":w["source"],"clean":w["clean"],
            "integrated_lock_sha256":w["integrated_lock_sha256"],"sealed_receipt_sha256":w["sealed_receipt_sha256"],
            "base_components_sha256":base_components_sha,"expanded_manifest_sha256":expanded_sha,
            "group_receipts":{g:r["receipt_sha256"] for g,r in manifest["groups"].items()},
            "qt_widget":widget_state(manifest["qt_widget"]),
            "owner_physical_test_approved":True,"physical_runtime_qualified":False,"ota_enabled":False,"public_distribution_approved":False}
def verify_review(w,base_sha,expanded_sha,manifest,review):
    expected=expected_review(w,base_sha,expanded_sha,manifest)
    need(type(review)is dict and review==expected and all(review[k] is v for k,v in expected.items() if type(v)is bool),"exact independent expanded test review required")
REGISTRY_ROWS=(
    "[psp]\nname = PlayStation Portable\nmaker = Sony\next = iso cso chd pbp\nrun = /usr/libexec/banana/run-owner-ppsspp %ROM%\nperf = performance\nalways = yes\n\n"
    "[ps2]\nname = PlayStation 2\nmaker = Sony\next = iso chd cso elf\nrun = /usr/libexec/banana/run-owner-armsx2 %ROM%\nperf = performance\nalways = yes\n\n"
    "[saturn]\nname = Sega Saturn\nmaker = Sega\next = chd cue iso m3u\nrun = /usr/libexec/banana/run-pirry-owner-test %ROM%\nperf = steady\nflat = yes\nalways = yes\n\n"
    "[dreamcast]\nname = Dreamcast\nmaker = Sega\next = chd gdi cdi cue\nrun = /usr/libexec/banana/run-owner-flycast %ROM%\nperf = performance\nalways = yes\n\n"
    "[fbneo]\nname = FinalBurn Neo\nmaker = Team FB Neo\next = zip 7z\nrun = /usr/libexec/banana/run-retroarch fbneo %ROM%\nperf = performance\naliases = fbneo, fbn, finalburn neo, finalburn, fba, arcade, neogeo, cps1, cps2, cps3\nalways = yes\n"
).encode()
def replace_registry(registry,hidden):
    groups=[x.lower() for x in re.findall(r"(?m)^\[([^]\r\n]+)\]$",registry.decode("utf-8"))]
    added={"psp","ps2","saturn","dreamcast","fbneo"};withheld=added-{"ps2"}
    need(len(groups)==len(set(groups)) and not added&set(groups) and {"nds","easyrpg","pc98"}<=set(groups),"expanded exact base registry mismatch")
    denies=hidden.decode("ascii").splitlines()
    need(len(denies)==len(set(denies)) and withheld<=set(denies) and {"n3ds","3ds_native"}<=set(denies),"expanded exact withheld list mismatch")
    # Historical three-SA review stays byte-exact. Only this newly reviewed
    # expanded derivative renames its two existing visible system labels.
    for old,new in ((b"[nds]\nname = Nintendo DS (BananaDS TEST)\n",b"[nds]\nname = Nintendo DS\n"),
                    (b"[easyrpg]\nname = EasyRPG (TEST)\n",b"[easyrpg]\nname = EasyRPG\n")):
        need(registry.count(old)==1,"expanded exact prior display label missing")
        registry=registry.replace(old,new)
    prefix=registry if registry.endswith(b"\n\n") else registry+(b"\n" if registry.endswith(b"\n") else b"\n\n")
    return prefix+REGISTRY_ROWS,"".join(x+"\n" for x in denies if x not in withheld).encode()
def transform(old,changed,version,manifest,components):
    R.check_root(old,version)
    need(old.read(B["NEW"])==B["NEW_CONTENT"] and old.read(SA["GPU_MARK"])==SA["GPU_BYTES"] and old.read(SA["MARK"])==SA["MARK_BYTES"] and old.read(SA["KYU_MARK"])==SA["KYU_BYTES"],"not exact reviewed three-SA derivative")
    paths=set(components);dirs=set(manifest["directories"])
    required_dirs={d for path in paths for d in R.parent_paths(path) if d!="/" and d not in old.entries}
    need(dirs==required_dirs and not dirs&paths,"expanded directory list differs from exact missing ancestors")
    # Existing parent links are not traversed by the pseudo transform.
    need(all(p in dirs or old.entries.get(p,("",))[0]=="D" for path in paths for p in R.parent_paths(path)),"non-directory expanded ancestor")
    need(not any(n in paths for n,_ in old.attrs) and not any(r[0]=="L" and r[1] in paths for r in old.entries.values()),"expanded replacement aliases/xattrs")
    for path,item in components.items():need(row_info(old,path)==item["row"]["before"],"expanded sealed before bytes mismatch "+path)
    # New links can resolve only to ordinary approved target entries. No host
    # filesystem resolution; no loops, directory escape, or unapproved link.
    for path,item in components.items():
        after=item["row"]["after"]
        if after["kind"]!="symlink":continue
        group=item["row"]["group"];target=safe_link(path,after["target"]);seen={path}
        for _ in range(32):
            need(target not in seen and authorized(group,target),"expanded symlink cycle/unauthorized target");seen.add(target)
            if target in components:
                need(components[target]["row"]["group"]==group,"cross-group target symlink")
                nxt=components[target]["row"]["after"]
                if nxt["kind"]=="file":break
                target=safe_link(target,nxt["target"])
            else:
                existing=old.entries.get(target,("",))
                if existing[0]=="S":
                    need(existing[3:5]==(0,0),"old provider alias not root-owned")
                    target=safe_link(target,existing[5]);continue
                need(existing[0]=="R" and existing[3:5]==(0,0),"expanded symlink unapproved target")
                if path.startswith("usr/lib/") and re.search(r"\.so(?:\.|$)",path):
                    with old.path.open("rb") as f:
                        f.seek(old.data_start+existing[6]);eh=f.read(min(20,existing[5]))
                    need(len(eh)==20 and eh[:6]==b"\x7fELF\x02\x01" and int.from_bytes(eh[18:20],"little")==183,
                         "old provider link target not actual native ELF")
                break
        else:need(False,"expanded symlink chain too long")
    registry,hidden=replace_registry(old.read(SA["REGISTRY"],128*1024),old.read(SA["WITHHELD"],128*1024))
    generated={SA["REGISTRY"]:registry,SA["WITHHELD"]:hidden}
    need(not any(n in generated for n,_ in old.attrs) and not any(r[0]=="L" and r[1] in generated for r in old.entries.values()),"expanded registry aliases")
    expected=old.semantics();stamp=old.entries[B["NEW"]][1]
    # Keep old metadata and unchanged inode bytes exactly. New directories and
    # files are explicit root:root, no device, hardlink, xattrs or sticky bits.
    for path in dirs:expected[path]=("D",stamp,0o755,0,0)
    for path,item in components.items():
        v=item["row"]["after"];before=old.entries.get(path);tm=before[1] if before else stamp
        expected[path]=("R",tm,v["mode"],0,0,v["bytes"],0,v["sha256"]) if v["kind"]=="file" else ("S",tm,v["mode"],0,0,v["target"])
    for path,data in generated.items():
        r=expected[path];expected[path]=r[:5]+(len(data),0,hashlib.sha256(data).hexdigest())
    order=sorted((r[6],n) for n,r in old.entries.items() if r[0]=="R")
    regular=[n for _,n in order]+sorted(n for n in paths if n not in old.entries and expected[n][0]=="R")
    offset=0;offsets={}
    for name in regular:offsets[name]=offset;offset+=expected[name][5]
    def line(name,r):
        path=encode_path(name);pfx=f"{r[0]} {r[1]} {r[2]:o} {r[3]} {r[4]}"
        if r[0]=="D":return path+b" "+pfx.encode()+b"\n"
        if r[0]=="R":return path+b" "+(pfx+f" {r[5]} {offsets[name]} {r[6]}\n").encode()
        if r[0]=="S":return path+b" "+(pfx+" "+r[5]+"\n").encode()
        raise ValueError("unexpected expanded record")
    with changed.open("xb") as out:
        for raw in old.lines:
            name,record=R.split_path(raw[:-1].decode("utf-8"))
            if record.startswith("R ") or name in paths and record.startswith("S "):out.write(line(name,expected[name]))
            else:out.write(raw)
        for name in sorted(dirs,key=lambda x:(x.count("/"),x)):out.write(line(name,expected[name]))
        for name in sorted(paths-set(old.entries)):out.write(line(name,expected[name]))
        out.write(R.MARKER)
        for name in regular:
            if name in generated:out.write(generated[name])
            elif name in components:
                p=components[name]["file"];r=expected[name]
                with p.open("rb") as f:need(R.hash_stream(f,r[5],out)==r[7] and not f.read(1),"expanded payload changed during copy "+name)
            else:old.file_hash(name,out)
    candidate=R.Pseudo(changed);R.check_root(candidate,version)
    need(candidate.semantics()==expected and candidate.attrs==old.attrs,"expanded actual pseudo delta mismatch")
    return expected
def measured_limit(actual,positive):
    # Complete measured input pseudo (including its own header) plus every
    # reviewed positive regular byte, a full maximum output header, and
    # bounded generated registry/marker text. Replacements only reduce this
    # conservative sum. Do not widen the established global cap.
    need(R.integer(actual,1,R.MAX_PSEUDO) and R.integer(positive,0,R.MAX_PSEUDO),"invalid measured pseudo inputs")
    bound=actual+positive+R.MAX_HEADER+512*1024
    need(bound<=R.MAX_PSEUDO,"actual expanded pseudo bound exceeds established cap")
    return bound
def switch(reconstructed,output,work,limit,root_limit,unsquash,mksquash,version,base_components,manifest,components):
    stamp,block,flags=R.image_info(reconstructed)
    need(R.integer(limit,1,R.MAX_PSEUDO),"invalid reconstructed input pseudo bound")
    R.export_pseudo(unsquash,reconstructed,work/"reconstructed.pf",limit)
    old=R.Pseudo(work/"reconstructed.pf")
    oldbytes=old.path.stat().st_size
    base_positive=sum(item["row"]["bytes"] for item in base_components.values())
    base_bound=measured_limit(oldbytes,base_positive)
    first=work/"three-sa.pf";SA["transform"](old,first,version,base_components)
    firstbytes=first.stat().st_size
    need(firstbytes<=base_bound,"three-SA pseudo exceeded measured bound")
    previous=R.Pseudo(first)
    expanded_positive=sum(item["row"]["after"]["bytes"] for item in components.values() if item["row"]["after"]["kind"]=="file")
    expanded_bound=measured_limit(firstbytes,expanded_positive)
    changed=work/"expanded-sa.pf";expected=transform(previous,changed,version,manifest,components)
    changedbytes=changed.stat().st_size
    need(changedbytes<=expanded_bound,"expanded pseudo exceeded measured bound")
    (work/"empty").mkdir();root=old.entries["/"]
    R.run([mksquash,work/"empty",output,"-pf",changed,"-noappend","-exit-on-error","-no-progress",
           "-comp","lz4","-b",str(block),"-processors","1","-mem","128M","-mkfs-time",str(stamp),
           "-root-time",str(root[1]),"-root-mode",format(root[2],"o"),"-root-uid",str(root[3]),"-root-gid",str(root[4])],root_limit)
    need(R.image_info(output)==(stamp,block,flags),"expanded packed root profile mismatch")
    R.export_pseudo(unsquash,output,work/"expanded-result.pf",expanded_bound)
    actual=R.Pseudo(work/"expanded-result.pf");R.check_root(actual,version)
    need(actual.semantics()==expected and actual.attrs==old.attrs and actual.read(B["NEW"])==B["NEW_CONTENT"] and
         actual.read(SA["GPU_MARK"])==SA["GPU_BYTES"] and "etc/banana/update-enabled" not in actual.entries,"expanded packed root actual delta mismatch")
    return {"global_cap":R.MAX_PSEUDO,"reconstructed_export_cap":limit,
            "reconstructed_actual_bytes":oldbytes,"base_positive_bytes":base_positive,
            "three_sa_cap":base_bound,"three_sa_actual_bytes":firstbytes,
            "expanded_positive_bytes":expanded_positive,"expanded_cap":expanded_bound,
            "expanded_actual_bytes":changedbytes,"packed_readback_actual_bytes":actual.path.stat().st_size}

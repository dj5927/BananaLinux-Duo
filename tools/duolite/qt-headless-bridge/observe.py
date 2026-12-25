# SPDX-License-Identifier: MIT
"""Private Weston parent-owned Pixman graph metadata only; no build/approval."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
CORE = runpy.run_path(str(HERE.parent / "qt6121-common-runtime/runtime-source-plan.py"))
G = runpy.run_path(str(HERE.parent / "public-build-gate.py"))
BASE = "679b9ead7620bbf193620d1ebf56f53c1764d37a"
WESTON_KEY = "weston/weston-14.0.2.tar.xz"
WESTON_SHA = "b47216b3530da76d02a3a1acbf1846a9cd41d24caa86448f9c46f78f20b6e0ac"
ON = {"WESTON", "WESTON_DEFAULT_HEADLESS", "WESTON_HEADLESS", "WESTON_SHELL_KIOSK",
      "WESTON_BANANA_PARENT_PIXMAN"}
OFF = {"WESTON_DEFAULT_DRM", "WESTON_DEFAULT_X11", "WESTON_DEFAULT_RDP", "WESTON_DEFAULT_WAYLAND",
       "WESTON_DRM", "WESTON_RDP", "WESTON_WAYLAND", "WESTON_X11", "WESTON_XWAYLAND",
       "WESTON_SCREENSHARE", "WESTON_SHELL_DESKTOP", "WESTON_SHELL_FULLSCREEN", "WESTON_SHELL_IVI",
       "WESTON_SIMPLE_CLIENTS", "WESTON_DEMO_CLIENTS", "CAGE", "WLROOTS", "XSERVER_XORG_SERVER",
       "SEATD", "LIBDISPLAY_INFO", "HWDATA", "LIBINPUT_PYTHON_TOOLS",
       "QT6BASE_XCB", "QT6BASE_EGLFS", "QT6BASE_LINUXFB"}


def need(ok, msg):
    if not ok: raise ValueError(msg)


def config(text):
    out = {}
    for line in text.splitlines():
        match = re.fullmatch(r"(BR2_[A-Z0-9_]+)=(.*)", line)
        if match:
            key, val=match.groups()
        else:
            match=re.fullmatch(r"# (BR2_[A-Z0-9_]+) is not set",line)
            if not match: continue
            key, val=match[1],"n"
        need(key not in out,"duplicate config symbol "+key)
        out[key]=val
    return out


def generate(base, out):
    src=base.read_text()
    before=config(src)
    need(before.get("BR2_PACKAGE_QT6BASE_BANANA_WAYLAND_RUNTIME")=="y" and before.get("BR2_PACKAGE_WESTON","n")=="n",
         "exact previously reviewed client-only Qt config required")
    updates={"BR2_PACKAGE_"+k:"y" for k in ON}
    updates.update({"BR2_PACKAGE_"+k:"n" for k in OFF if k.startswith("WESTON")})
    kept=[]
    for line in src.splitlines():
        val=config(line)
        if not set(val) & set(updates): kept.append(line)
    for k,v in sorted(updates.items()):
        kept.append(k+"=y" if v=="y" else "# "+k+" is not set")
    with out.open("x") as f:f.write("\n".join(kept)+"\n")


def verify(base, actual, model):
    old,new=(config(x.read_text()) for x in (base,actual))
    for key in ON:
        need(new.get("BR2_PACKAGE_"+key)=="y","missing selected exact compositor flag "+key)
    for key in OFF:
        need(new.get("BR2_PACKAGE_"+key,"n")=="n","forbidden compositor/client flag "+key)
    need(new.get("BR2_PACKAGE_WESTON_DEFAULT_COMPOSITOR")=='"headless"',"wrong backend")
    need(all(new.get(k,"n")==v for k,v in old.items() if k.startswith("BR2_PACKAGE_QT6")),
         "existing Qt selection changed")
    # No existing configured package may be silently removed; new dependencies
    # and optional configure metadata are still reviewed below.
    need(not any(v=="y" and k.startswith("BR2_PACKAGE_") and new.get(k,"n")!="y" for k,v in old.items()),
         "existing package removed")
    need(new.get("BR2_PACKAGE_QT6BASE_BANANA_WAYLAND_RUNTIME")=="y" and
         (new.get("BR2_BANANA_DUOLITE","n")=="y")==(model=="lite"),"wrong model")
    return {k:{"before":old.get(k),"after":new.get(k)} for k in sorted(old.keys()|new.keys())
            if old.get(k)!=new.get(k)}


def row(v):
    return {k:v.get(k) for k in ("version","licenses","license_files","redistributable","dependencies","downloads","install_target","install_staging")}


def closure(info):
    stack=["weston"]; seen=set()
    while stack:
        n=stack.pop()
        if n in seen:continue
        need(n in info,"missing Weston dependency "+n)
        seen.add(n)
        stack.extend(info[n].get("dependencies",[]))
    need(not any(n.startswith(("banana-","libretro-","qt6","host-qt6")) or n in ("linux","mesa3d-adreno",
        "cage","wlroots","xwayland","freerdp","seatd","libdisplay-info","hwdata","webp") for n in seen),
        "unrelated, GPU/media or DRM compositor graph selected")
    return sorted(seen)


def read(p):return CORE["read"](p)
def sha(p):return CORE["file_hash"](p)
def write(p,v):return CORE["write"](p,v)


def observe(a):
    br=a.br.resolve(strict=True); out=a.out.resolve(strict=True); src=a.source.resolve(strict=True)
    need(br!=out and src!=out and out not in br.parents and not any((out/x).exists() for x in ("host","target","images")),"fresh metadata only")
    need(subprocess.check_output(["git","-C",br,"rev-parse","HEAD"],text=True).strip()==BASE,"wrong Buildroot")
    oldplan=read(a.qt_plan); oldarchive=read(a.qt_archive); oldlegal=read(a.qt_legal)
    need(oldplan["model"]==a.model and oldplan["compile_approved"] is False and oldlegal["compile_approved"] is False
         and oldlegal["exit_code"]==0 and oldlegal["errors"]==[] and oldarchive["plan_sha256"]==sha(a.qt_plan)
         and oldlegal["plan_sha256"]==sha(a.qt_plan) and oldlegal["archive_receipt_sha256"]==sha(a.qt_archive),
         "invalid exact prior runtime receipt")
    prior=read(a.sdk_archive); priorlegal=read(a.sdk_legal)
    need(prior["graph_sha256"]==priorlegal["graph_sha256"] and priorlegal["exit_code"]==0 and priorlegal["errors"]==[],
         "invalid old isolated Weston/Qt actual identity")
    priorpins={e["key"]:e["sha256"] for e in prior["archives"]}
    need(priorpins.get(WESTON_KEY)==WESTON_SHA,"prior exact Weston pin absent")
    before=read(a.qt_graph)
    need(sha(a.qt_graph)==oldplan["graph_file_sha256"],"Qt prior exact graph changed")
    cfgdelta=verify(a.base_config,out/".config",a.model)
    cmd=["make","-C",br,"O="+str(out),"BR2_EXTERNAL="+str(src/"buildroot"),"BR2_PRIMARY_SITE=","BR2_BACKUP_SITE="]
    if a.model=="sm7750":cmd.append("BR2_CMAKE_CANDIDATES=")
    actual=json.loads(subprocess.check_output(cmd+["-s","--no-print-directory","show-info"],text=True,timeout=120))
    write(out/"weston-show-info.json",actual)
    added=sorted(actual.keys()-before.keys()); removed=sorted(before.keys()-actual.keys())
    changed={n:{"before":row(before[n]),"after":row(actual[n])} for n in sorted(before.keys()&actual.keys()) if row(before[n])!=row(actual[n])}
    need(not removed,"previous Qt graph removed packages")
    need(actual["weston"]["version"]=="14.0.2" and actual["weston"]["licenses"]=="MIT" and actual["weston"]["license_files"]==["COPYING"],
        "wrong exact Weston source or notice declaration")
    packages={}; archives={}; unreviewed=[]
    for name in closure(actual):
        v=actual[name]; pkg={"version":v.get("version"),"licenses":v.get("licenses"),"license_files":v.get("license_files",[]),
             "dependencies":sorted(v.get("dependencies",[])),"package_type":v.get("type"),"downloads":[]}
        for item in v.get("downloads",[]):
            key=v["dl_dir"]+"/"+item["source"]
            need(G["TOKEN"].fullmatch(v["dl_dir"]) and G["TOKEN"].fullmatch(item["source"]) and item["uris"],"unsafe source identity")
            for uri in item["uris"]: G["origin"](uri)
            digest=G["hash_declarations"](v,item["source"],br,src)
            oldmatch=oldarchive["archives"].get(key,{}).get("sha256")==digest
            isolatedmatch=priorpins.get(key)==digest
            if not (oldmatch or isolatedmatch):unreviewed.append(key)
            need(key not in archives or archives[key]["sha256"]==digest,"archive collision")
            archives[key]={"sha256":digest,"origins":item["uris"],"matched_corrected_qt_actual":oldmatch,
                           "matched_prior_isolated_actual":isolatedmatch}
            pkg["downloads"].append(key)
        packages[name]=pkg
    need(archives[WESTON_KEY]["sha256"]==WESTON_SHA,"exact Weston archive changed")
    result={"scope":"private parent-owned headless Pixman metadata only","model":a.model,"roots":["weston"],
            "qt_plan_sha256":sha(a.qt_plan),"qt_archive_sha256":sha(a.qt_archive),"qt_legal_sha256":sha(a.qt_legal),
            "sdk_archive_sha256":sha(a.sdk_archive),"sdk_legal_sha256":sha(a.sdk_legal),
            "base_config_sha256":sha(a.base_config),"config_sha256":sha(out/".config"),
            "graph_file_sha256":sha(out/"weston-show-info.json"),"config_delta":cfgdelta,
            "added_packages":added,"removed_packages":removed,"changed_existing":changed,
            "packages":packages,"archives":archives,"unreviewed_archives":sorted(set(unreviewed)),
            "compile_approved":False,"runtime_admitted":False,"distribution_approved":False}
    write(out/"weston-source-plan.json",result)
    print(json.dumps({"model":a.model,"added_packages":added,"changed_existing":list(changed),"closure_packages":len(packages),
          "archive_count":len(archives),"unreviewed_archives":result["unreviewed_archives"],
          "extra_actual_source_keys":sorted(k for k,v in archives.items() if not v["matched_corrected_qt_actual"])},sort_keys=True))
    need(not unreviewed,"unreviewed exact archive identities")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    pre=sub.add_parser("generate")
    pre.add_argument("--base",type=Path,required=True);pre.add_argument("--out",type=Path,required=True)
    q=sub.add_parser("observe")
    q.add_argument("--model",choices=("lite","sm7750"),required=True)
    for k in ("br","out","source","base-config","qt-graph","qt-plan","qt-archive","qt-legal","sdk-archive","sdk-legal"):
        q.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    try:
        if a.action=="generate":generate(a.base,a.out)
        else:observe(a)
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as e:p.exit(1,"Weston graph refused: "+str(e)+"\n")


if __name__=="__main__":main()


# SPDX-License-Identifier: MIT
"""Read-only actual named Weston software runtime projection. Never copy/install.
Only fixed executable/kiosk/headless backend and recursive ELF providers.
Existing root providers are preserved, not overwritten by the Weston build.
"""
import argparse
import importlib.util
import json
from pathlib import Path,PurePosixPath
import os
import re
import subprocess

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("qt_abi",HERE.parent/"qt6121-common-runtime/audit-projection-abi.py")
B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B)
I=B.I;A=B.A
ROOTS=("usr/bin/weston","usr/lib/weston/kiosk-shell.so","usr/lib/libweston-14/headless-backend.so")
PRIVATE_NAME="libexec_weston.so.0"
PRIVATE_ALIAS="usr/lib/weston/"+PRIVATE_NAME
PRIVATE_VERSIONED="usr/lib/weston/libexec_weston.so.0.0.0"
STOCK_RPATHS={"usr/bin/weston":[["RPATH","/usr/lib/weston"]],
              "usr/lib/weston/kiosk-shell.so":[["RPATH","$ORIGIN"]]}
need=B.need


def elf(path,executable=False):
    with path.open("rb") as f:h=f.read(20)
    need(len(h)==20 and h[:6]==b"\x7fELF\x02\x01" and int.from_bytes(h[18:20],"little")==183 and
         int.from_bytes(h[16:18],"little") in ((2,3) if executable else (3,)),"not exact AArch64 ELF "+path.name)
    d=subprocess.check_output(["readelf","-W","-d",path],text=True,timeout=30)
    names=re.findall(r"\(SONAME\).*?\[([^\]]+)\]",d)
    deps=re.findall(r"\(NEEDED\).*?\[([^\]]+)\]",d)
    tags=[list(x) for x in re.findall(r"\((RPATH|RUNPATH)\).*?\[([^\]]+)\]",d)]
    rpaths=[v for _,v in tags]
    need(len(names)<=1 and len(set(deps))==len(deps) and all(A.TOKEN.fullmatch(x) for x in names+deps),"unsafe ELF dynamic entry")
    result={"soname":names,"needed":deps,"rpaths":rpaths,"rpath_tags":tags}
    if executable:
        p=subprocess.check_output(["readelf","-W","-l",path],text=True,timeout=30)
        interp=re.findall(r"Requesting program interpreter: ([^\]]+)\]",p)
        need(len(interp)==1 and interp[0] in ("/lib/ld-linux-aarch64.so.1","/lib64/ld-linux-aarch64.so.1"),"wrong Weston interpreter")
        result["interpreter"]=interp[0]
    return result


def provider_optional(root,name):
    hits=set()
    for folder in A.LIBDIRS:
        try:hits.add(A.resolve(root,folder+"/"+name))
        except FileNotFoundError:pass
    need(len(hits)<=1,"ambiguous reference provider "+name)
    if not hits:return None
    p=hits.pop();need(p.is_file(),"reference provider is not regular")
    return p


def exact_rpaths(rel,info):
    expected=STOCK_RPATHS.get(rel,[])
    need(info["rpath_tags"]==expected and info["rpaths"]==[v for _,v in expected],
         "unexpected Weston runtime RPATH/RUNPATH "+rel)


def exact_private_provider(root):
    # Upstream 14.0.2 stock Weston executable/kiosk load their own private
    # helper through exact target-root/ORIGIN RPATHs. Never add a generic
    # libdir alias or generic RPATH/path search to make it resolve.
    need(provider_optional(root,PRIVATE_NAME) is None,"unexpected generic private Weston provider alias")
    alias=root/PRIVATE_ALIAS;actual=root/PRIVATE_VERSIONED
    if not (os.path.lexists(alias) or os.path.lexists(actual)):return None
    need(alias.parent.resolve(strict=True)==alias.parent and alias.is_symlink() and
         os.readlink(alias)==PurePosixPath(PRIVATE_VERSIONED).name and actual.is_file() and not actual.is_symlink() and
         A.resolve(root,PRIVATE_ALIAS)==actual,"unexpected exact private Weston provider path/alias")
    return actual


def chain(root,relative,selected):
    # Keep exact target-confined leaf aliases; never follow host symlinks.
    r=PurePosixPath(relative)
    need(not r.is_absolute() and ".." not in r.parts,"unsafe path")
    target=A.resolve(root,relative)
    need(target.is_file(),"runtime leaf missing")
    selected.add(target.relative_to(root).as_posix())
    p=root/relative;seen=set()
    while p.is_symlink():
        name=p.relative_to(root).as_posix()
        need(name not in seen,"alias cycle");seen.add(name);selected.add(name)
        dest=PurePosixPath(os.readlink(p))
        need(not dest.is_absolute(),"absolute alias requires separate review")
        normalized=os.path.normpath(str(PurePosixPath(name).parent/dest))
        need(not normalized.startswith("../") and not normalized.startswith("/"),"runtime alias escape")
        p=root/normalized
    return target


def scan(target,reference=None):
    target=target.resolve(strict=True);ref=reference.resolve(strict=True) if reference else None
    need(target!=Path("/") and target.is_dir() and (ref is None or ref!=target and ref!=Path("/") and ref.is_dir()),"distinct actual roots required")
    selected=set();roots={};queue=[];providers={};checked={};errors=[]
    observed_modules=[]
    for dirname in ("usr/lib/weston","usr/lib/libweston-14"):
        folder=A.resolve(target,dirname)
        need(folder.is_dir(),"missing exact Weston module directory")
        for f in sorted(folder.iterdir()):
            if f.name.endswith(".so"):
                observed_modules.append(f.relative_to(target).as_posix())
                need(not re.match(r"^(?:drm-backend|rdp-backend|vnc-backend|wayland-backend|x11-backend|pipewire-backend|gl-renderer|color-lcms|desktop-shell|ivi-shell|fullscreen-shell|xwayland|screen-share)\.so$",f.name),
                     "forbidden backend/renderer/shell present "+f.name)
    need(not (target/"usr/bin/seatd").exists() and not (target/"usr/sbin/seatd").exists(),"seat daemon in named target")
    for r in ROOTS:
        f=chain(target,r,selected);roots[f]=r;queue.append(f)
        if ref:
            old=I.file_info(ref,r)
            need(old is None or old==I.file_info(target,r),"Weston fixed runtime path conflicts with reference "+r)
    while queue:
        f=queue.pop()
        rel=f.relative_to(target).as_posix()
        if rel in checked:continue
        d=elf(f,roots.get(f)==ROOTS[0]);checked[rel]=d
        if rel in ROOTS or rel==PRIVATE_VERSIONED:
            exact_rpaths(rel,d)
        elif d["rpath_tags"] or d["rpaths"]:
            # Only selected new providers reach this queue. Raw named
            # libtool builds can retain a build-host search path. Record
            # every such blocker without admitting or changing those bytes.
            errors.append("unadmitted raw selected provider RPATH/RUNPATH "+rel)
        if "interpreter" in d:
            loader=d["interpreter"].lstrip("/")
            A.resolve(target,loader)
            if ref:need(A.resolve(ref,loader).is_file(),"reference loader missing")
        for name in d["needed"]:
            need(not re.match(r"^(?:libQt6|libEGL\.so|libGLES|libgbm\.so|libseat\.so)",name),
                 "unexpected GPU/Qt/full-seat provider "+name)
            if name==PRIVATE_NAME:
                need(rel in STOCK_RPATHS,"private Weston provider used outside stock fixed caller")
            if name in providers:continue
            actual=exact_private_provider(target) if name==PRIVATE_NAME else A.provider(target,name)
            need(actual is not None,"missing exact private Weston provider")
            old=(exact_private_provider(ref) if name==PRIVATE_NAME else provider_optional(ref,name)) if ref else None
            actual_info=elf(actual)
            if name==PRIVATE_NAME:exact_rpaths(actual.relative_to(target).as_posix(),actual_info)
            need(actual_info["soname"]==[name],"wrong actual provider SONAME "+name)
            if old:
                old_info=elf(old);exact_rpaths(old.relative_to(ref).as_posix(),old_info)
                need(old_info["soname"]==[name],"wrong reference provider SONAME "+name)
                delta=B.differs(B.exported(actual),B.exported(old))
                if delta["missing"] or delta["changed"]:errors.append("preserved existing provider ABI delta "+name)
                providers[name]={"action":"preserve-existing","actual":actual.relative_to(target).as_posix(),
                    "actual_identity":I.file_info(target,actual.relative_to(target).as_posix()),
                    "actual_rpath_tags":actual_info["rpath_tags"],
                    "reference":old.relative_to(ref).as_posix(),
                    "reference_identity":I.file_info(ref,old.relative_to(ref).as_posix()),
                    "reference_rpath_tags":old_info["rpath_tags"],"abi":delta}
                # The actual final root recursive audit checks preserved
                # providers' own dependencies. Never harvest unrelated new
                # runtime files merely because a preserved provider depends
                # on them in the separate Weston build.
            else:
                protected=re.fullmatch(r"(?:ld-linux[^/]*|lib(?:c|m|dl|rt|pthread|resolv|anl|gcc_s|stdc\+\+|gomp|atomic|nss_[\w]+)\.so(?:\..*)?)",name)
                if protected:
                    if ref:errors.append("missing protected existing provider "+name)
                    providers[name]={"action":"preserve-existing-required","actual":actual.relative_to(target).as_posix(),
                        "actual_identity":I.file_info(target,actual.relative_to(target).as_posix()),
                        "actual_rpath_tags":actual_info["rpath_tags"]}
                    continue
                added_alias=False
                if name==PRIVATE_NAME:
                    need(chain(target,PRIVATE_ALIAS,selected)==actual,"wrong exact private Weston alias")
                    added_alias=True
                for folder in (() if name==PRIVATE_NAME else A.LIBDIRS):
                    alias=target/folder/name
                    # Parent aliases (lib -> usr/lib) are original root
                    # metadata, not copied. Select actual ordinary folder.
                    if alias.parent.is_symlink():continue
                    try:resolved=A.resolve(target,folder+"/"+name)
                    except FileNotFoundError:continue
                    if resolved==actual:
                        chain(target,folder+"/"+name,selected);added_alias=True
                need(added_alias,"missing exact actual SONAME alias "+name)
                providers[name]={"action":"add-review" if ref else "candidate-unreviewed",
                    "actual":actual.relative_to(target).as_posix(),"actual_identity":I.file_info(target,actual.relative_to(target).as_posix()),
                    "actual_rpath_tags":actual_info["rpath_tags"]}
                queue.append(actual)
    files={}
    for rel in sorted(selected):
        # No generic program, daemon, data or device-control projection.
        need(rel in ROOTS or rel.startswith(("usr/lib/","lib/","lib64/","usr/lib64/")),"unexpected Weston runtime path "+rel)
        now=I.file_info(target,rel);old=I.file_info(ref,rel) if ref else None
        need(now and now["kind"] in ("regular","symlink"),"unexpected path kind")
        if ref and old and old!=now:errors.append("new Weston projection conflicts with existing path "+rel)
        files[rel]={"actual":now,"prior":old,"change":"same" if old==now else "add-review" if ref else "candidate-unreviewed"}
    return {"scope":"actual named Weston headless/kiosk ELF projection only","fixed_roots":list(ROOTS),
            "reference_root":str(ref) if ref else None,"files":files,"providers":providers,"elf":checked,
            "observed_modules":observed_modules,
            "regular_bytes":sum(v["actual"]["bytes"] for v in files.values() if v["actual"]["kind"]=="regular"),
            "errors":errors,"projection_approved":False,"runtime_admitted":False,"physical_qualified":False,"distribution_approved":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build",type=Path,required=True);p.add_argument("--reviewed-legal-sha256",required=True)
    p.add_argument("--reference",type=Path);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    try:
        need((a.build/"weston-compile.exit").read_text().strip()=="0" and
             A.file_digest(a.build/"weston-legal-audit.json")==a.reviewed_legal_sha256,"no actual successful exact Weston build")
        j=scan(a.build/"target",a.reference)
        j["source_plan_sha256"]=A.file_digest(a.build/"weston-source-plan.json")
        j["legal_sha256"]=a.reviewed_legal_sha256;j["compile_log_sha256"]=A.file_digest(a.build/"weston-compile.log")
        with a.output.open("x") as f:f.write(json.dumps(j,sort_keys=True,separators=(",",":"))+"\n")
        print(json.dumps({"files":len(j["files"]),"providers":len(j["providers"]),"regular_bytes":j["regular_bytes"],"errors":j["errors"]}))
        if j["errors"]:p.exit(1)
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as e:p.exit(1,"Weston actual projection refused: "+str(e)+"\n")


if __name__=="__main__":main()


# SPDX-License-Identifier: MIT
"""One exact private Weston dependency compile after actual reviewed legal.
No Qt/Mesa rebuild, rootfs finalization, install/deploy or runtime admission.
The package target has its ordinary private Buildroot staging/target output;
only a separately reviewed runtime projection may ever enter a device root.
"""
import argparse
import json
import os
from pathlib import Path
import re
import runpy
import signal
import subprocess
import tempfile
import time

HERE=Path(__file__).resolve().parent
Q=runpy.run_path(str(HERE.parent/"qt6121-common-runtime/run-package-compile.py"))
need=Q["need"];sha=Q["sha"];read=Q["read"];resources=Q["resources"]


def exact_recipe(br,src):
    paths=("package/weston/Config.in","package/weston/weston.mk")
    patch=src/"tools/duolite/qt-headless-bridge/buildroot-weston-parent-pixman.patch"
    sha(patch)
    # Reconstruct only the two reviewed recipe files from pinned pristine
    # Buildroot and the exact source patch. Never modify the real tree.
    with tempfile.TemporaryDirectory(prefix="weston-recipe-check-") as td:
        temp=Path(td)
        for name in paths:
            f=temp/name;f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(subprocess.check_output(["git","-C",br,"show","HEAD:"+name]))
        subprocess.run(["git","apply",patch],cwd=temp,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        for name in paths:
            need(sha(br/name)==sha(temp/name),"actual reviewed Weston recipe drift "+name)


def reviewed(out,br,src,expected):
    need(re.fullmatch(r"[0-9a-f]{64}",expected),"exact independently reviewed legal hash required")
    V=runpy.run_path(str(src/"tools/duolite/qt-headless-bridge/verify-legal-input.py"))
    plan=V["check"](out/".config",src,br)
    need(plan["roots"]==["weston"] and not any(n.startswith(("qt6","host-qt6")) or n=="mesa3d-adreno"
        for n in plan["packages"]),"unrelated Qt/GPU package in Weston compile closure")
    lp=out/"weston-legal-audit.json"
    need(sha(lp)==expected and (out/"weston-legal.exit").read_text().strip()=="0","not exact successful reviewed legal")
    legal=read(lp)
    need(legal["scope"]=="actual private named Weston headless legal only; no compile or distribution approval" and
         legal["exit_code"]==0 and legal["compile_approved"] is False and legal["distribution_approved"] is False and
         legal["runtime_admitted"] is False and legal["physical_qualified"] is False and
         not any(legal[k] for k in ("errors","missing_packages","extra_packages","missing_notices","extra_notices","changed_prior_notices","duplicate_packages")),
         "incomplete exact named Weston legal")
    need(legal["plan_sha256"]==sha(out/"weston-source-plan.json") and
         legal["archive_receipt_sha256"]==sha(out/"weston-archive-receipt.json") and
         legal["log_sha256"]==sha(out/"weston-legal-info.log") and
         legal["initial_audit_sha256"]==sha(out/"weston-legal-initial-audit.json") and
         legal["prior_corrected_qt_legal_sha256"]==sha(out/"evidence/qt-legal.json") and
         legal["additional_actual_source_notice_sha256"]==sha(out/"evidence/actual-additional-source-notices.json"),
         "actual reviewed legal binding drift")
    root=out/"legal-info"
    need(set(legal["manifest_reports"])=={"manifest.csv","host-manifest.csv"},"manifest roster")
    for name,v in legal["manifest_reports"].items():
        need(sha(root/name)==v["sha256"],"actual legal manifest drift")
    notices={}
    for dirname in ("licenses","host-licenses"):
        for p in (root/dirname).rglob("*"):
            need(not p.is_symlink(),"unexpected symlink legal notice")
            if p.is_file():notices[p.relative_to(root).as_posix()]={"sha256":sha(p),"bytes":p.stat().st_size}
    need(notices==legal["notices"],"actual notice roster/bytes drift")
    need(len(legal["verified_additional_actual_notices"])==7 and
         all(notices[k]==v for k,v in legal["verified_additional_actual_notices"].items()),"new actual notice drift")
    exact_recipe(br,src)
    return plan["model"]


def graph_recheck(out,br,src,model):
    cmd=["make","-C",br,"O="+str(out),"BR2_EXTERNAL="+str(src/"buildroot"),"BR2_PRIMARY_SITE=","BR2_BACKUP_SITE="]
    if model=="sm7750":cmd.append("BR2_CMAKE_CANDIDATES=")
    actual=json.loads(subprocess.check_output(cmd+["-s","--no-print-directory","show-info"],text=True,timeout=120))
    need(actual==read(out/"weston-show-info.json"),"fresh actual named graph changed since review")


def run(a):
    out,br,src=(p.resolve(strict=True) for p in (a.out,a.br,a.source))
    cpus={int(n) for n in a.cpus.split(",")}
    need(len(cpus)==2 and os.getuid()!=0 and os.readlink("/proc/self/ns/net")!=a.parent_netns and
         set(os.sched_getaffinity(0))==cpus and a.ack_private_compile,"require exact reviewed two CPUs in unprivileged offline namespace")
    need(out.parent/"br"==br and out.parent/"source"==src and not any((out/n).exists() for n in
         ("weston-compile.log","weston-compile.exit","images")) and resources(out),"separate prepared legal/source output and resources required")
    model=reviewed(out,br,src,a.reviewed_legal_sha256)
    graph_recheck(out,br,src,model)
    cmd=["make","-C",str(br),"O="+str(out),"BR2_EXTERNAL="+str(src/"buildroot"),
         "BR2_DL_DIR="+str(out/"dl"),"BR2_CCACHE_DIR="+str(out/"ccache"),"BR2_PRIMARY_SITE=","BR2_BACKUP_SITE=",
         "BR2_JLEVEL=2","-j2"]
    if model=="sm7750":
        cmd+=["BR2_CMAKE_CANDIDATES=","SM7750_WESTON_HEADLESS_COMPILE_OPT_IN=reviewed-private-weston-compile-v1",
              "SM7750_WESTON_REVIEWED_LEGAL_SHA256="+a.reviewed_legal_sha256,"sm7750-common-weston-headless-compile"]
    elif model=="lite":
        cmd+=["weston"]
    else:raise ValueError("wrong model")
    with (out/"weston-compile.log").open("x") as log:
        proc=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        try:
            while proc.poll() is None:
                if not resources(out):
                    log.write("\nWeston named compile stopped: resource guard\n");log.flush()
                    os.killpg(proc.pid,signal.SIGTERM)
                    try:proc.wait(30)
                    except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
                    break
                time.sleep(15)
            code=proc.wait()
        except BaseException:
            if proc.poll() is None:os.killpg(proc.pid,signal.SIGTERM);proc.wait()
            raise
    with (out/"weston-compile.exit").open("x") as f:f.write(str(code)+"\n")
    return code


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("out","br","source"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--reviewed-legal-sha256",required=True)
    p.add_argument("--verify-only",action="store_true")
    p.add_argument("--parent-netns");p.add_argument("--cpus");p.add_argument("--ack-private-compile",action="store_true")
    a=p.parse_args()
    try:
        if a.verify_only:
            need(not a.parent_netns and not a.cpus and not a.ack_private_compile,"verify-only excludes compile flags")
            reviewed(a.out.resolve(strict=True),a.br.resolve(strict=True),a.source.resolve(strict=True),a.reviewed_legal_sha256)
            print("PASS")
        else:
            need(a.parent_netns and a.cpus,"missing private compilation controls");p.exit(run(a))
    except (OSError,KeyError,TypeError,ValueError,subprocess.SubprocessError) as e:p.exit(1,"Private Weston compile refused: "+str(e)+"\n")


if __name__=="__main__":main()


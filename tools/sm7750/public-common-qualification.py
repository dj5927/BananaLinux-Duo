#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Exact public common SM7750 source metadata/legal observation only.

Never compiles a target, writes firmware, activates a model or produces an
approval/redistribution receipt. No owner files are accessed.
"""
import csv
import json
import os
import re
from pathlib import Path
import runpy
import sys

BASE=Path(__file__).resolve().parents[1]/"duolite"
w=runpy.run_path(str(BASE/"public-rootfs-metadata-witness.py"))
g=w["g"];need=g["need"];digest=g["digest"];canon=g["canon"]
GRAPH="35c6c0f3e1c23917db4014e1cbd855ea3c51c631d01adc7ce4ab0ad042a9f300"
ARCHIVES="2385a5646d2c765f4eddc27b31c7fc9d269fd571937d0816696215723c783eb1"
CONFIG="2fe3874dc0979f4cf7c25ddef6f2c7dd5372ee3e562dff0a6605a1c28390531e"
SCOPE="SM7750 source-only observation; no compile or rights approval"
COUNT=166;ARCHIVE_COUNT=144
def config(path):
    path=Path(path).absolute()
    need(path.name==".config" and path.is_file() and not path.is_symlink() and path.resolve()==path,"unsafe actual config")
    data={}
    for line in path.read_text().splitlines():
        if not line.startswith("BR2_") or "=" not in line:continue
        k,v=line.split("=",1)
        need(k not in data,"duplicate config symbol")
        data[k]=v
    need(data.get("BR2_HOST_GCC_AT_LEAST_12")=="y","unsupported host compiler capability")
    # Only absolute source-path and detected host GCC feature variables
    # may differ between cloud and a dedicated standard Linux runner.
    fixed={k:v for k,v in data.items() if k not in ("BR2_DEFCONFIG","BR2_EXTERNAL_BANANA_PATH")
           and not k.startswith("BR2_HOST_GCC_AT_LEAST_")}
    need(digest(canon(fixed))==CONFIG,"SM7750 resolved config hash mismatch")
    need(all(data.get(k)=="y" for k in ("BR2_BANANA_SM7750_BETA3_CANDIDATE","BR2_BANANA_SM7750_USERSPACE",
         "BR2_BANANA_SM7750_RA_VULKAN_COMPILE","BR2_INIT_NONE","BR2_DOWNLOAD_FORCE_CHECK_HASHES")),"wrong SM profile")
    need(not any(data.get(k)=="y" for k in ("BR2_LINUX_KERNEL","BR2_PACKAGE_LINUX_FIRMWARE","BR2_TARGET_ROOTFS_SQUASHFS",
        "BR2_PACKAGE_QCOM_RMTFS","BR2_PACKAGE_QCOM_TQFTPSERV","BR2_PACKAGE_SDL2_KMSDRM",
        "BR2_BANANA_DUOLITE","BR2_BANANA_BOARD_DUO","BR2_BANANA_BOARD_DUOLITE_PLUS")),"hardware/image package selected")
    return CONFIG
def stage(repo,commit,repository,work):
    w["stage"](repo,commit,repository,work)
    info=w["verify_source"](Path(work))
    need(info["workflow_sha256"].get(g["SM_COMMON_WORKFLOW"])==g["SM_COMMON_WORKFLOW_SHA"],
         "unreviewed common workflow bytes")
def exact_map(plan):
    need(len(plan)==COUNT and digest(canon(plan))==GRAPH,"unreviewed SM canonical graph")
    out={}
    for k,v in plan.items():
        for entry in v["downloads"]:
            h=entry["sha256"]
            if h is None:
                need(k in ("banana-ui","bananad") and entry["uris"]==["local:"+{"banana-ui":"ui","bananad":"system/bananad"}[k]],
                     "unexpected local source")
                continue
            key=v["dl_dir"]+"/"+entry["source"]
            need(g["path_ok"](key) and g["DIGEST"].fullmatch(h) and (key not in out or out[key]==h),"unsafe archive")
            out[key]=h
    need(len(out)==ARCHIVE_COUNT and digest(canon(out))==ARCHIVES,"unreviewed SM exact archive map")
    return out
def graph(work):
    work=Path(work).resolve(strict=True)
    config(work/"out/.config")
    w["observe"](work)
    plan=json.loads(g["safe_file"](work,"witness-graph.json").read_text())
    exact_map(plan)
    print("SM_COMMON_GRAPH "+canon({"packages":COUNT,"archives":ARCHIVE_COUNT,"graph_sha256":GRAPH,"archive_map_sha256":ARCHIVES,"config_sha256":CONFIG,"scope":SCOPE}).decode())
def plan(work):
    work=Path(work).resolve(strict=True)
    info=w["verify_source"](work);config(work/"out/.config")
    need(not any((work/"dl").iterdir()),"legal observation requires empty download directory")
    graph=json.loads(g["safe_file"](work,"witness-graph.json").read_text())
    archives=exact_map(graph)
    receipt={"scope":SCOPE,"source":info,"graph_sha256":GRAPH,"archive_map_sha256":ARCHIVES,
             "config_sha256":CONFIG,"archives":archives}
    with (work/"out/sm7750-common-legal-plan.json").open("xb") as f:f.write(canon(receipt))
    print("SM_COMMON_LEGAL_PLAN "+canon({"scope":SCOPE,"sha256":digest(canon(receipt)),"source":info,"archives":ARCHIVE_COUNT}).decode())
def gate(cfg,receipt):
    config(cfg)
    p=Path(receipt).absolute()
    need(p.is_file() and not p.is_symlink() and p.resolve()==p,"missing exact source-only legal plan")
    j=json.loads(p.read_text())
    need(j.get("scope")==SCOPE and j.get("graph_sha256")==GRAPH and j.get("archive_map_sha256")==ARCHIVES and
         j.get("config_sha256")==CONFIG and len(j.get("archives",{}))==ARCHIVE_COUNT and digest(canon(j["archives"]))==ARCHIVES,
         "invalid exact source-only legal plan")
    source=j.get("source",{})
    need(source.get("repository")=="dj5927/BananaLinux-Duo" and g["DIGEST"].fullmatch(source.get("source_inventory_sha256","")) and
         source.get("workflow_sha256",{}).get(g["SM_COMMON_WORKFLOW"])==g["SM_COMMON_WORKFLOW_SHA"],"wrong source identity")
    return j
def downloads(work):
    work=Path(work).resolve(strict=True);info=w["verify_source"](work)
    receipt=gate(work/"out/.config",work/"out/sm7750-common-legal-plan.json")
    need(receipt["source"]==info,"source identity changed")
    plan=json.loads(g["safe_file"](work,"witness-graph.json").read_text())
    expected=exact_map(plan);need(receipt["archives"]==expected,"archive plan changed")
    for name,h in sorted(expected.items()):
        p=g["safe_file"](work/"dl",name);need(g["file_digest"](p)==h,"archive SHA mismatch "+name)
        print("SM_COMMON_ARCHIVE "+canon({"key":name,"sha256":h,"bytes":p.stat().st_size}).decode())
    print("SM_COMMON_DOWNLOADS "+canon({"count":ARCHIVE_COUNT,"sha256":ARCHIVES}).decode())
def inspect_legal_completion(work,rc):
    # The aggregate README is created only after package prerequisites succeed.
    # Report the actual failed make status before touching aggregate outputs.
    rc=int(rc)
    files=("legal-info.log","out/legal-info/README","out/legal-info/manifest.csv",
           "out/legal-info/host-manifest.csv")
    present={}
    for name in files:
        try:
            g["safe_file"](work,name);present[name]=True
        except (OSError,ValueError):
            present[name]=False
    print("SM_COMMON_OFFLINE_LEGAL_STATUS "+canon({"exit_code":rc,"present":present}).decode(),flush=True)
    if rc==0 and all(present.values()):
        return
    if present["legal-info.log"]:
        p=g["safe_file"](work,"legal-info.log")
        print("SM_COMMON_LEGAL_INCOMPLETE "+canon({"exit_code":rc,"present":present,
                "log_sha256":g["file_digest"](p),"log_bytes":p.stat().st_size}).decode(),flush=True)
        # Bounded diagnostics only; never publish the complete raw runner log.
        with p.open("rb") as f:
            f.seek(max(0,p.stat().st_size-512*1024))
            lines=f.read().decode("utf-8",errors="replace").splitlines()
        selected=[line for line in lines if re.search(r"error|fatal|refused|permission denied|must install|no such file|not found",line,re.I)]
        for kind,items in (("error",selected[-40:]),("tail",lines[-80:])):
            for line in items:
                print("SM_COMMON_LEGAL_DIAGNOSTIC "+canon({"kind":kind,"text":line[:1200]}).decode())
    else:
        print("SM_COMMON_LEGAL_INCOMPLETE "+canon({"exit_code":rc,"present":present}).decode())
    raise ValueError("offline legal-info incomplete; no legal result issued")
def report(work,rc):
    work=Path(work).resolve(strict=True);inspect_legal_completion(work,rc);downloads(work)
    log=g["safe_file"](work,"legal-info.log").read_text(errors="replace")
    out=work/"out/legal-info";readme=g["safe_file"](out,"README").read_text(errors="replace")
    traces={"readme":readme,"log":log}
    errors={k:sorted(x.strip() for x in v.splitlines() if x.strip().startswith("ERROR:")) for k,v in traces.items()}
    warnings={k:sorted(x.strip() for x in v.splitlines() if x.strip().startswith("WARNING:")) for k,v in traces.items()}
    for k,items in errors.items():
        for x in items:print("SM_COMMON_LEGAL_ERROR "+canon({"where":k,"text":x}).decode())
    for k,items in warnings.items():
        for x in items:print("SM_COMMON_LEGAL_WARNING "+canon({"where":k,"text":x}).decode())
    notices=[];manifests={}
    for name in ("manifest.csv","host-manifest.csv"):
        p=g["safe_file"](out,name)
        rows=list(csv.reader(p.open(newline="",encoding="utf-8")))
        need(rows and rows[0][0].strip().upper()=="PACKAGE","missing legal-info manifest")
        manifests[name]={"sha256":g["file_digest"](p),"rows":len(rows)-1}
        for row in rows[1:]: print("SM_COMMON_LEGAL_MANIFEST "+canon({"manifest":name,"row":row}).decode())
    for directory in ("licenses","host-licenses"):
        root=out/directory
        need(root.is_dir() and not root.is_symlink(),"missing notice tree")
        for p in sorted(root.rglob("*")):
            need(not p.is_symlink(),"unexpected notice symlink")
            if p.is_file():
                rel=p.relative_to(out).as_posix()
                row={"path":rel,"sha256":g["file_digest"](g["safe_file"](out,rel)),"bytes":p.stat().st_size}
                notices.append(row);print("SM_COMMON_LEGAL_NOTICE "+canon(row).decode())
    result={"scope":SCOPE,"exit_code":int(rc),"errors":errors,"warnings":warnings,"warnings_sha256":digest(canon(warnings)),
            "log_sha256":g["file_digest"](work/"legal-info.log"),"readme_sha256":digest(readme.encode()),
            "manifests":manifests,"notices_count":len(notices),"notices_sha256":digest(canon(notices))}
    print("SM_COMMON_LEGAL_RESULT "+canon(result).decode())
    need(int(rc)==0 and not any(errors.values()),"actual legal-info failed")
    # Machine-readable current observation, not a compile permit; exact
    # reviewed rights and actual repeated stable fields are checked separately.
    with (work/"out/sm7750-common-legal-result.json").open("xb") as f:f.write(canon(result))
if __name__=="__main__":
    try:
        action=sys.argv[1]
        if action=="stage" and len(sys.argv)==6:stage(*sys.argv[2:])
        elif action=="graph" and len(sys.argv)==3:graph(sys.argv[2])
        elif action=="plan" and len(sys.argv)==3:plan(sys.argv[2])
        elif action=="gate" and len(sys.argv)==4:gate(*sys.argv[2:]);print("PASS")
        elif action=="downloads" and len(sys.argv)==3:downloads(sys.argv[2])
        elif action=="report" and len(sys.argv)==4:report(*sys.argv[2:])
        else:raise ValueError("invalid SM source witness action")
    except (OSError,ValueError,KeyError,TypeError) as e:
        print("REFUSED: "+str(e),file=sys.stderr);sys.exit(1)

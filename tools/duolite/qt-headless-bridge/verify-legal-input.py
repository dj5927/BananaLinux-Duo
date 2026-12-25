# SPDX-License-Identifier: MIT
"""Recheck exact private named Weston graph/source bytes; no compile permit."""
import json
from pathlib import Path
import runpy
import subprocess
import sys

HERE=Path(__file__).resolve().parent
O=runpy.run_path(str(HERE/"observe.py"))
G=O["G"]; C=O["CORE"]
need=O["need"]; sha=O["sha"]; read=O["read"]


def check(config,source,buildroot):
    cfg,src,br=(Path(x).absolute() for x in (config,source,buildroot));out=cfg.parent
    need(cfg.name==".config" and out.name in ("lite","sm7750") and src==out.parent/"source" and br==out.parent/"br" and
         all(x.resolve(strict=True)==x for x in (cfg,src,br)),"wrong canonical independent Weston workspace")
    need(subprocess.check_output(["git","-C",br,"rev-parse","HEAD"],text=True).strip()==O["BASE"],"wrong Buildroot")
    planpath=out/"weston-source-plan.json";graphpath=out/"weston-show-info.json";archivepath=out/"weston-archive-receipt.json"
    plan,graph,actual=(read(p) for p in (planpath,graphpath,archivepath))
    model=out.name
    need(plan["scope"]=="private parent-owned headless Pixman metadata only" and plan["model"]==model and
         plan["roots"]==["weston"] and plan["compile_approved"] is False and plan["runtime_admitted"] is False and
         plan["distribution_approved"] is False and plan["removed_packages"]==[] and plan["unreviewed_archives"]==[],
         "wrong named Weston scope or unresolved source")
    need(plan["config_sha256"]==sha(cfg) and plan["graph_file_sha256"]==sha(graphpath) and
         actual["plan_sha256"]==sha(planpath) and actual["compile_approved"] is False,"actual graph/config/source receipt drift")
    evidence=out/"evidence"
    for file,key in (("base.config","base_config_sha256"),("qt-plan.json","qt_plan_sha256"),("qt-archive.json","qt_archive_sha256"),
                     ("qt-legal.json","qt_legal_sha256"),("sdk-archive.json","sdk_archive_sha256"),("sdk-legal.json","sdk_legal_sha256")):
        need(sha(evidence/file)==plan[key],"prior evidence drift "+file)
    oldplan,oldarchive,oldlegal,sdkarchive,sdklegal=(read(evidence/p) for p in
        ("qt-plan.json","qt-archive.json","qt-legal.json","sdk-archive.json","sdk-legal.json"))
    need(oldplan["model"]==model and oldarchive["plan_sha256"]==sha(evidence/"qt-plan.json") and
         oldlegal["exit_code"]==0 and oldlegal["errors"]==[] and sdkarchive["graph_sha256"]==sdklegal["graph_sha256"] and
         sdklegal["exit_code"]==0 and sdklegal["errors"]==[],"old actual source/legal evidence invalid")
    need(O["verify"](evidence/"base.config",cfg,model)==plan["config_delta"],"actual Weston config delta drift")
    pkgs=plan["packages"]
    need(set(pkgs)==set(O["closure"](graph)) and (model!="sm7750" or "host-cmake" in pkgs),"wrong exact Weston dependency closure")
    prior={x["key"]:x["sha256"] for x in sdkarchive["archives"]}
    additional=read(evidence/"actual-additional-source-notices.json")
    need(additional["compile_approved"] is False and additional["distribution_approved"] is False,
         "unexpected additional source claim")
    computed={}
    for name,row in pkgs.items():
        v=graph[name]
        need((row["version"],row["licenses"],row["license_files"],row["dependencies"],row["package_type"])==
             (v.get("version"),v.get("licenses"),v.get("license_files",[]),sorted(v.get("dependencies",[])),v.get("type")),
             "observed named package metadata drift "+name)
        downloads=[]
        for item in v.get("downloads",[]):
            key=v["dl_dir"]+"/"+item["source"]
            need(G["TOKEN"].fullmatch(v["dl_dir"]) and G["TOKEN"].fullmatch(item["source"]),"unsafe archive key")
            digest=G["hash_declarations"](v,item["source"],br,src)
            for uri in item["uris"]:G["origin"](uri)
            r=plan["archives"][key]
            match_old=oldarchive["archives"].get(key,{}).get("sha256")==digest
            match_sdk=prior.get(key)==digest
            need(r=={"sha256":digest,"origins":item["uris"],"matched_corrected_qt_actual":match_old,"matched_prior_isolated_actual":match_sdk}
                 and (match_old or match_sdk),"unreviewed archive "+key)
            if not match_old:
                need(additional["archives"][key]["actual_archive"]==actual["archives"][key],"additional actual archive receipt mismatch "+key)
            p=C["path"](out/"dl",key)
            need(sha(p)==digest==actual["archives"][key]["sha256"] and p.stat().st_size==actual["archives"][key]["bytes"],
                 "actual archive bytes drift "+key)
            computed[key]=digest;downloads.append(key)
        need(downloads==row["downloads"],"archive roster drift")
    need(computed=={k:v["sha256"] for k,v in plan["archives"].items()}==
         {k:v["sha256"] for k,v in actual["archives"].items()},"extra/missing source archives")
    need(computed[O["WESTON_KEY"]]==O["WESTON_SHA"],"wrong exact Weston archive")
    return plan


if __name__=="__main__":
    try:
        need(len(sys.argv)==4,"wrong gate arguments")
        check(*sys.argv[1:]);print("PASS")
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as e:
        print("REFUSED: "+str(e),file=sys.stderr);sys.exit(1)


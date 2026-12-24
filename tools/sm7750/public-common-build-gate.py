#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Draft exact inert SM common compile gate; no approved lock is supplied.

Only an independently reviewed actual SM legal witness can populate the
separate compile lock and rights matrix. Source/local fixture tests cannot
create a legal or physical approval. No firmware or boot image is admitted.
"""
import json,os,runpy,subprocess,sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
q=runpy.run_path(str(HERE/"public-common-qualification.py"))
w=q["w"];g=q["g"];need=g["need"];digest=g["digest"];canon=g["canon"];git=g["git"]
LOCK="tools/sm7750/public-common-build-lock.json"
RIGHTS="docs/SM7750-PUBLIC-COMMON-RIGHTS.json"
SCOPE="sm7750-owner-clean-common-target-finalize-only"
PERMIT="sm7750-common-userspace-compile-permit.json"
# Cross-control cycle prevention. These exact ordinary source controls are
# independently validated by the current Lite/SA/Qt gates, not SM inputs.
# SM lock first, then Qt, SA, rootfs last; rights remain ordinary source.
SA_VARIANTS=("bananads","easyrpg","kyuhachi","gbads","ppsspp-sa","ppsspp-sa-vulkan",
             "duckstation-legacy","armsx2","superdrastic")
CONTROL=frozenset((LOCK,g["LOCK"],"tools/duolite/qt6121-common-sdk/public-graph-lock.json",
                  "tools/duolite/qt6121-common-sdk/public-compile-lock.json",
                  *(f"tools/duolite/public-sa-locks/{k}.json" for k in SA_VARIANTS),
                  *(f"tools/duolite/public-sa-source-plans/{k}.json" for k in SA_VARIANTS)))
def scope_inventory(repo,commit):
    import hashlib
    rows=[];workflows={};seen=set();entries=[]
    for raw in git(repo,"ls-tree","-rz","--full-tree",commit).split(b"\0"):
        if not raw:continue
        header,path=raw.split(b"\t",1);mode,kind,oid=header.decode().split();name=path.decode()
        need(g["path_ok"](name) and name not in seen and kind=="blob" and mode in ("100644","100755","120000"),"unsafe Git tree path")
        seen.add(name)
        need(not name.startswith("ota/") and name!="ota","private OTA feed present")
        if name in CONTROL:continue
        entries.append((name,mode,oid))
    proc=subprocess.Popen(["git","-C",str(repo),"cat-file","--batch"],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    try:
        for name,mode,oid in sorted(entries):
            proc.stdin.write((oid+"\n").encode());proc.stdin.flush()
            got,kind,n=proc.stdout.readline().decode().split()
            need(got==oid and kind=="blob","wrong source blob")
            data=proc.stdout.read(int(n));need(proc.stdout.read(1)==b"\n","truncated source blob")
            need(hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==oid,"Git blob mismatch")
            if name.startswith(".github/workflows/"):
                need(name in g["WORKFLOW_PATHS"] and mode=="100644","unexpected workflow "+name)
                workflows[name]=digest(data)
            else:rows.append([name,mode,digest(data)])
    finally:
        proc.stdin.close();proc.stdout.close();need(proc.wait()==0,"Git source batch failed")
    need(set(workflows)==set(g["WORKFLOW_PATHS"]),"incomplete exact workflow map")
    return {"source_entry_count":len(rows),"source_inventory_sha256":digest(canon(rows)),"workflow_sha256":workflows}

def read_lock(lock,rights):
    need(lock.get("schema")=="sm7750-public-common-build-lock-v1" and lock.get("scope")==SCOPE and
         lock.get("repository")=="dj5927/BananaLinux-Duo" and lock.get("buildroot_commit")==g["BUILDROOT"],"wrong SM compile lock identity")
    need(lock.get("rights_status")=="reviewed-development-only" and lock.get("target_finalize_only") is True and
         lock.get("redistribution_allowed") is False and lock.get("firmware_allowed") is False,"wrong compile-only scope")
    need(lock.get("graph_sha256")==q["GRAPH"] and lock.get("archive_map_sha256")==q["ARCHIVES"] and lock.get("config_sha256")==q["CONFIG"] and
         lock.get("package_count")==q["COUNT"] and lock.get("archive_count")==q["ARCHIVE_COUNT"],"wrong exact SM graph or config lock")
    need(g["DIGEST"].fullmatch(lock.get("source_inventory_sha256","")) and isinstance(lock.get("source_entry_count"),int),"missing reviewed source inventory")
    need(lock.get("rights_sha256")==digest(canon(rights)),"wrong canonical rights document digest")
    workflows=lock.get("workflow_sha256",{})
    need(set(workflows)==set(g["WORKFLOW_PATHS"]) and all(g["DIGEST"].fullmatch(v) for v in workflows.values()),"unreviewed workflow map")
    for key in ("QT_WORKFLOW","SM_KERNEL_WORKFLOW","SM_COMMON_WORKFLOW","SM_COMPILE_WORKFLOW","DC_SATURN_LEGAL_WORKFLOW","DC_SATURN_COMPILE_WORKFLOW"):
        need(workflows.get(g[key])==g[key+"_SHA"],"unreviewed exact workflow "+key)
    actual=lock.get("actual_legal_witness",{})
    need(all(isinstance(actual.get(k),int) and actual[k]>0 for k in ("run","job","notices_count")) and
         all(g["DIGEST"].fullmatch(actual.get(k,"")) for k in ("notices_sha256","warnings_sha256","legal_result_sha256")) and
         isinstance(actual.get("source_head"),str) and len(actual["source_head"])==40 and all(c in "0123456789abcdef" for c in actual["source_head"]) and
         isinstance(actual.get("source_tree"),str) and len(actual["source_tree"])==40 and all(c in "0123456789abcdef" for c in actual["source_tree"]) and
         actual.get("graph_sha256")==q["GRAPH"] and actual.get("archive_map_sha256")==q["ARCHIVES"] and actual.get("exit_code")==0 and
         actual.get("errors")=={"log":[],"readme":[]},"actual SM legal evidence missing/incomplete")
    need(isinstance(actual.get("manifest_rows"),dict) and set(actual["manifest_rows"])=={"manifest.csv","host-manifest.csv"} and
         all(isinstance(n,int) and n>0 for n in actual["manifest_rows"].values()),"missing actual legal manifests")
    need(rights.get("schema")=="sm7750-public-common-rights-v1" and rights.get("scope")==SCOPE and
         rights.get("source_review")=="reviewed" and rights.get("legal_witness")==actual and
         rights.get("redistribute") is False and rights.get("commercial_use") is False,"SM source/rights review absent")
    packages=rights.get("packages",{})
    need(len(packages)==q["COUNT"],"wrong actual review package count")
    for name,row in packages.items():
        need(g["TOKEN"].fullmatch(name) and row.get("status")=="reviewed" and
             isinstance(row.get("basis"),str) and row["basis"].strip() and
             isinstance(row.get("obligations"),str) and row["obligations"].strip(),"missing package rights review "+name)
    return lock
def stage(repo,commit,repository,work):
    repo=Path(repo).resolve(strict=True);work=Path(work).resolve(strict=True)
    need(repository=="dj5927/BananaLinux-Duo" and git(repo,"rev-parse","HEAD").decode().strip()==commit,"wrong exact public checkout")
    lock=read_lock(json.loads(git(repo,"show",commit+":"+LOCK)),json.loads(git(repo,"show",commit+":"+RIGHTS)))
    actual=scope_inventory(repo,commit)
    need(all(lock[k]==actual[k] for k in actual),"SM compile source scope changed")
    w["stage"](repo,commit,repository,work)
    source=w["verify_source"](work)
    need(source["commit"]==commit and source["workflow_sha256"]==actual["workflow_sha256"],"compile materialized source drift")
    with (work/"sm-common-build-reviewed.json").open("xb") as f:f.write(canon({"scope":SCOPE,"lock":lock,"source":source}))
    print("SM_COMMON_COMPILE_SOURCE "+canon({"scope":SCOPE,"source":source,"compile_scope":actual}).decode())
def reviewed(work):
    work=Path(work).resolve(strict=True)
    receipt=json.loads(g["safe_file"](work,"sm-common-build-reviewed.json").read_text())
    source=w["verify_source"](work)
    need(receipt.get("scope")==SCOPE and receipt.get("source")==source,"reviewed materialized source drift")
    root=work/"source";lock=read_lock(json.loads(g["safe_file"](root,LOCK).read_text()),json.loads(g["safe_file"](root,RIGHTS).read_text()))
    need(lock==receipt.get("lock"),"materialized compile lock changed")
    return lock
def graph(work):
    work=Path(work).resolve(strict=True);lock=reviewed(work)
    q["graph"](work)
    plan=json.loads(g["safe_file"](work,"witness-graph.json").read_text())
    rights=json.loads(g["safe_file"](work/"source",RIGHTS).read_text())
    need(set(plan)==set(rights["packages"]),"actual package rights matrix differs from canonical graph")
    q["plan"](work)
def build_legal(work):
    work=Path(work).resolve(strict=True);lock=reviewed(work);q["downloads"](work)
    legal_path="out/sm7750-common-legal-result.json"
    result=json.loads(g["safe_file"](work,legal_path).read_text())
    actual=lock["actual_legal_witness"]
    need(result.get("scope")==q["SCOPE"] and result.get("exit_code")==0 and result.get("errors")=={"log":[],"readme":[]} and
         all(result.get(k)==actual[k] for k in ("warnings_sha256","notices_count","notices_sha256")),"actual repeated legal notices or warnings differ")
    need({k:v["rows"] for k,v in result["manifests"].items()}==actual["manifest_rows"],"actual repeated legal manifest row counts differ")
    for k,v in result["manifests"].items():
        need(g["file_digest"](g["safe_file"](work,"out/legal-info/"+k))==v["sha256"],"current legal manifest changed")
    permit={"scope":SCOPE,"lock_sha256":digest(canon(lock)),"source":w["verify_source"](work),
            "legal_result_sha256":g["file_digest"](g["safe_file"](work,legal_path)),
            "legal_plan_sha256":g["file_digest"](g["safe_file"](work,"out/sm7750-common-legal-plan.json"))}
    with (work/"out"/PERMIT).open("xb") as f:f.write(canon(permit))
    print("SM_COMMON_COMPILE_LEGAL_GATE "+canon({"scope":SCOPE,"warnings_sha256":actual["warnings_sha256"],"notices_sha256":actual["notices_sha256"]}).decode())
def gate(cfg,permit,src):
    cfg=Path(cfg).absolute();q["config"](cfg);src=Path(src).resolve(strict=True)
    out=cfg.parent;work=out.parent
    need(out.name=="out" and Path(permit).absolute()==out/PERMIT,"wrong compile permit path")
    need(src==work/"source","compile source does not match isolated verified staging")
    p=json.loads(g["safe_file"](out,PERMIT).read_text())
    lock=read_lock(json.loads(g["safe_file"](src,LOCK).read_text()),json.loads(g["safe_file"](src,RIGHTS).read_text()))
    receipt=json.loads(g["safe_file"](work,"sm-common-build-reviewed.json").read_text())
    need(p.get("scope")==SCOPE and p.get("lock_sha256")==digest(canon(lock)) and p.get("source")==receipt.get("source") and
         lock==receipt.get("lock"),"missing reviewed actual compile permit")
    need(p.get("legal_result_sha256")==g["file_digest"](g["safe_file"](out,"sm7750-common-legal-result.json")) and
         p.get("legal_plan_sha256")==g["file_digest"](g["safe_file"](out,"sm7750-common-legal-plan.json")),"legal evidence changed")
    print("PASS")
if __name__=="__main__":
    try:
        action=sys.argv[1]
        if action=="stage" and len(sys.argv)==6:stage(*sys.argv[2:])
        elif action=="graph" and len(sys.argv)==3:graph(sys.argv[2])
        elif action=="legal" and len(sys.argv)==3:build_legal(sys.argv[2])
        elif action=="gate" and len(sys.argv)==5:gate(*sys.argv[2:])
        else:raise ValueError("wrong compile gate action")
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as e:
        print("REFUSED: "+str(e),file=sys.stderr);sys.exit(1)

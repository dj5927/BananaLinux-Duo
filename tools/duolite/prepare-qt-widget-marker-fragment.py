#!/usr/bin/env python3
"""Stage only the exact Qt marker delta after independently approved actual A probe.

The previous bridge fragment stays untouched. The later full manifest preparer
independently checks the exact packed A receipt, probe and all component rows.
No root/image/profile/approval is created by this utility.
"""
import argparse,json,runpy,sys
from pathlib import Path
M=runpy.run_path(str(Path(__file__).with_name("prepare-expanded-owner-manifests.py")))
X=M["X"];R=M["R"];need=R.require
FORMAT="duolite-reviewed-qt-widget-marker-only-selection-v1"
FRAGMENT="duolite-expanded-positive-group-fragment-v1"
def write(path,obj):
    with path.open("x") as f:json.dump(obj,f,sort_keys=True,indent=2);f.write("\n")
    return R.digest(path)
def stage(a):
    review=M["C"]["checked"](a.review,a.review_sha,2*1024**2)
    need(type(review)is dict and set(review)=={"format","old_bridge_fragment_sha256","qt_widget_probe",
         "owner_private_marker_approved","physical_runtime_qualified","public_distribution_approved"} and
         review["format"]==FORMAT and review["old_bridge_fragment_sha256"]==a.bridge_sha and
         review["owner_private_marker_approved"] is True and review["physical_runtime_qualified"] is False and
         review["public_distribution_approved"] is False,"exact separate private Widget marker review required")
    old=M["C"]["checked"](a.bridge,a.bridge_sha,2*1024**2)
    need(old.get("format")==FRAGMENT and old.get("group")=="qt-widget-bridge" and set(old["files"])==X["BRIDGE_ELFS"],
         "exact inert three-ELF bridge fragment required")
    M["canonical_file"](old["receipt"],old["receipt_sha256"])
    p=review["qt_widget_probe"]
    need(type(p)is dict and set(p)=={"probe_path","probe_sha256","candidate_path","candidate_sha256","candidate_bytes",
         "stage1_receipt_path","stage1_receipt_sha256"},"invalid exact candidate/probe input")
    candidate=M["canonical_file"](p["candidate_path"],p["candidate_sha256"],p["candidate_bytes"])
    before=M["C"]["checked"](Path(p["stage1_receipt_path"]),p["stage1_receipt_sha256"],8*1024**2)
    probe=M["C"]["checked"](Path(p["probe_path"]),p["probe_sha256"],2*1024**2)
    need(before.get("candidate_root")==M["C"]["identity"](candidate) and
         before.get("qt_widget")=={"enabled":False,"probe_sha256":None,"candidate_sha256":None} and
         probe.get("candidate")==before["candidate_root"] and probe.get("model")=="lite" and
         probe.get("actual_three_exit_codes")==[0,0,0] and probe.get("actual_qpa_trace") is True and
         all(probe.get(k) is False for k in ("actual_device_open_attempts","physical_scanout_qualified","physical_input_qualified","distribution_approved")),
         "not positive exact previous inert root probe")
    out=M["B"]["fresh_dir"](a.out);out.mkdir(mode=0o700);root=out/"qt-widget-bridge";root.mkdir(mode=0o700)
    rows={}
    for rel,row in old["files"].items():
        M["stage_file"](root,rel,Path(old["root"])/rel,row["after"]);rows[rel]=row
    mark=root/X["QT_WIDGET_MARKER"];mark.parent.mkdir(parents=True,exist_ok=True)
    with mark.open("xb") as f:f.write(X["QT_WIDGET_BYTES"])
    mark.chmod(0o444);rows[X["QT_WIDGET_MARKER"]]={"after":X["file_info"](mark)}
    r=out/"qt-widget-bridge-activated-receipt.json"
    rs=write(r,{"format":"duolite-private-qt-widget-marker-positive-stage-v1","activation_review_sha256":a.review_sha,
                "prior_bridge_fragment_sha256":a.bridge_sha,"prior_bridge_receipt_sha256":old["receipt_sha256"],
                "probe_sha256":p["probe_sha256"],"candidate_sha256":p["candidate_sha256"],
                "files":rows,"physical_runtime_qualified":False})
    f=out/"qt-widget-bridge-positive-fragment.json"
    print("Exact activated fragment only, independent full manifest review required:",
          write(f,{"format":FRAGMENT,"group":"qt-widget-bridge","root":str(root),"receipt":str(r),"receipt_sha256":rs,
                   "source_commits":old["source_commits"],"files":rows}))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("review","bridge","out"):p.add_argument("--"+n,type=Path,required=True)
    for n in ("review-sha","bridge-sha"):p.add_argument("--"+n,required=True)
    try:stage(p.parse_args())
    except (OSError,ValueError,TypeError,KeyError,RuntimeError) as e:sys.exit("Qt marker staging refused: "+str(e))

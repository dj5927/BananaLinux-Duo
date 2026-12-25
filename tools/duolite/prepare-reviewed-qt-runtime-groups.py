#!/usr/bin/env python3
"""Stage only independently approved actual Lite Qt/Weston/bridge positive leaves.

The exact review input is supplied by the independent reviewer. This utility
never approves a selection, adds the Widget activation marker, writes a root,
publishes, or creates an image/OTA profile. Use only after review SHA approval.
"""
import argparse,json,os,runpy,stat,sys
from pathlib import Path
M=runpy.run_path(str(Path(__file__).with_name("prepare-expanded-owner-manifests.py")))
X=M["X"];R=M["R"];need=R.require
GROUPS={"qt6","weston-headless","qt-widget-bridge"}
FORMAT="duolite-reviewed-private-qt-runtime-selection-v1"
SCOPE="exact owner-local Lite Qt/Weston/bridge positive runtime selection; no activation or physical/public qualification"
FRAGMENT="duolite-expanded-positive-group-fragment-v1"
def write(path,obj):
    with path.open("x") as f:json.dump(obj,f,sort_keys=True,indent=2);f.write("\n")
    return R.digest(path)
def stage(a):
    review=M["C"]["checked"](a.review,a.review_sha,4*1024**2)
    need(type(review)is dict and set(review)=={"format","scope","groups","owner_private_selection_approved","physical_runtime_qualified","public_distribution_approved"} and
         review["format"]==FORMAT and review["scope"]==SCOPE and review["owner_private_selection_approved"] is True and
         review["physical_runtime_qualified"] is False and review["public_distribution_approved"] is False and
         type(review["groups"])is dict and set(review["groups"])==GROUPS,"exact independent private runtime review required")
    out=M["B"]["fresh_dir"](a.out);out.mkdir(mode=0o700)
    allnames=set()
    for group,g in sorted(review["groups"].items()):
        need(type(g)is dict and set(g)=={"source_commits","receipts","files"} and type(g["files"])is dict and
             type(g["receipts"])is list and g["receipts"] and type(g["source_commits"])is list and g["source_commits"],"invalid exact group selection")
        for rec in g["receipts"]:
            need(type(rec)is dict and set(rec)=={"path","sha256"},"invalid actual source receipt identity")
            M["canonical_file"](rec["path"],rec["sha256"])
        gr=out/group;gr.mkdir(mode=0o700);rows={}
        for rel,selected in sorted(g["files"].items()):
            X["safe_name"](rel)
            need(rel not in allnames and rel!=X["QT_WIDGET_MARKER"] and X["authorized"](group,rel) and
                 type(selected)is dict and set(selected)=={"source","after"},"unreviewed/duplicate runtime selection "+rel)
            row=selected["after"];X["valid_info"](rel,row)
            source=Path(selected["source"]);need(source.is_absolute(),"actual source path must be absolute")
            M["stage_file"](gr,rel,source,row)
            if row["kind"]=="file":
                q=gr/rel;elf=X["verify_elf"](q,group,rel)
                if rel in X["ELF_REQUIRED"] or group=="qt6" and ".so" in Path(rel).name:
                    need(elf,"expected native runtime ELF "+rel)
            rows[rel]={"after":row};allnames.add(rel)
        need(X["REQUIRED"][group]<=set(rows),"incomplete actual selected runtime group "+group)
        receipt=out/(group+"-positive-stage-receipt.json")
        rs=write(receipt,{"format":"duolite-private-runtime-positive-stage-v1","scope":SCOPE,
                          "review_sha256":a.review_sha,"group":group,"source_receipts":g["receipts"],
                          "source_commits":g["source_commits"],"files":rows,"activation_marker_present":False})
        fragment={"format":FRAGMENT,"group":group,"root":str(gr),"receipt":str(receipt),"receipt_sha256":rs,
                  "source_commits":g["source_commits"],"files":rows}
        path=out/(group+"-positive-fragment.json")
        print(group,len(rows),write(path,fragment))
    print("Exact approved runtime leaves staged; Widget remains inert. Separate full manifest review required.")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--review",type=Path,required=True)
    p.add_argument("--review-sha",required=True);p.add_argument("--out",type=Path,required=True)
    try:stage(p.parse_args())
    except (ValueError,TypeError,KeyError,OSError,RuntimeError) as e:sys.exit("Runtime positive staging refused: "+str(e))

#!/usr/bin/env python3
"""Combine previously approved exact Lite component fragments, manifest only.

No root/image/profile, no approval. Rebind the exact actual Qt-parent target
UI and exact final Git source archive; the later manifest preparer verifies
the complete prior packed root and, for activation, the actual prior probe.
"""
import argparse,hashlib,json,os,re,runpy,stat,sys,tarfile
from pathlib import Path
M=runpy.run_path(str(Path(__file__).with_name("prepare-expanded-owner-manifests.py")))
X=M["X"];R=M["R"];need=R.require
FRAGMENT="duolite-expanded-positive-group-fragment-v1"
def read(path,digest):
    p=M["canonical_file"](path,digest)
    return M["C"]["checked"](p,digest,8*1024**2)
def combine(a):
    p=read(a.known,a.known_sha)
    need(p.get("format")=="private-known-component-plan-partial-not-a-compose-plan" and p.get("remaining")==["flycast","qt6"],
         "not exact previously reviewed 12-group preflight")
    base=p["base_components"];groups=p["expanded_groups"]
    need(set(base)==set(M["SA"]["COMPONENTS"]) and len(groups)==12,"known component count changed")
    for k,f,digest in (("flycast",a.flycast,a.flycast_sha),("qt6",a.qt6,a.qt6_sha),
            ("weston-headless",a.weston,a.weston_sha),("qt-widget-bridge",a.bridge,a.bridge_sha)):
        g=read(f,digest)
        need(g.get("format")==FRAGMENT and g.get("group")==k and
             set(g)=={"format","group","root","receipt","receipt_sha256","source_commits","files"},
             "invalid exact positive group fragment "+k)
        groups[k]={x:v for x,v in g.items() if x not in ("format","group")}
    need(set(groups)==X["GROUPS"],"missing full private group roster")
    ui=M["canonical_file"](a.ui,a.ui_sha)
    ui_receipt=read(a.ui_receipt,a.ui_receipt_sha)
    need(ui_receipt.get("format")=="duolite-private-qt-parent-native-ui-witness-v1" and
         ui_receipt.get("candidate")=={"bytes":ui.stat().st_size,"sha256":a.ui_sha} and
         ui_receipt.get("prior",{}).get("sha256")==base["usr/bin/banana-ui"]["sha256"] and
         ui_receipt.get("actual_compiler_exit")==0 and ui_receipt.get("headless_private_qt_action_absent") is True and
         all(ui_receipt.get(k) is False for k in ("physical_runtime_qualified","runtime_marker_admitted","qt_runtime_linked","public_distribution_approved")),
         "not exact approved new unprofiled native parent UI")
    base["usr/bin/banana-ui"]={"kind":"elf","path":str(ui),"receipt":str(a.ui_receipt),
        "receipt_sha256":a.ui_receipt_sha,"source_commit":ui_receipt["source_commit"],
        "sha256":a.ui_sha,"bytes":ui.stat().st_size,"mode":0o755}
    need(re.fullmatch(r"[0-9a-f]{40}",a.archive_commit),"missing exact source archive commit")
    ar=M["canonical_file"](a.archive,a.archive_sha)
    probe=None
    if a.activation is not None:
        need(a.activation_sha is not None,"missing exact activation input review")
        act=read(a.activation,a.activation_sha)
        need(act.get("format")=="duolite-reviewed-qt-widget-marker-only-selection-v1" and
             act.get("owner_private_marker_approved") is True and act.get("physical_runtime_qualified") is False and
             act.get("public_distribution_approved") is False,"exact independent activation review required")
        probe=act["qt_widget_probe"]
        bridge_receipt=read(Path(groups["qt-widget-bridge"]["receipt"]),groups["qt-widget-bridge"]["receipt_sha256"])
        need(bridge_receipt.get("activation_review_sha256")==a.activation_sha,"activated bridge fragment not exact review")
    else:need(a.activation_sha is None,"unexpected activation review digest")
    seen=set()
    with tarfile.open(ar,"r:") as t:
        def source(row,meta):
            M["archive_bytes"](t,row["source_rel"],meta["sha256"],meta["bytes"],meta["mode"])
        for rel,row in base.items():
            need(rel not in seen,"duplicate base component");seen.add(rel)
            if row["kind"]=="script":source(row,row);row["source_commit"]=a.archive_commit
            else:
                M["canonical_file"](row["path"],row["sha256"],row["bytes"])
                M["canonical_file"](row["receipt"],row["receipt_sha256"])
        for k,g in groups.items():
            M["canonical_file"](g["receipt"],g["receipt_sha256"])
            root=Path(g["root"]);need(root.is_absolute() and root.is_dir() and root.resolve(strict=True)==root,"unsafe positive fragment root")
            observed={f.relative_to(root).as_posix() for f in root.rglob("*") if f.is_file() or f.is_symlink()}
            need(observed==set(g["files"]),"fragment contains extra/missing positive files "+k)
            for rel,row in g["files"].items():
                X["safe_name"](rel);need(rel not in seen and X["authorized"](k,rel),"duplicate or unauthorized positive path "+rel);seen.add(rel)
                meta=row["after"];X["valid_info"](rel,meta);f=root/rel
                if meta["kind"]=="file":
                    need(f.resolve(strict=True)==f and f.stat().st_nlink==1 and X["file_info"](f)==meta,"actual positive file drift "+rel)
                else:need(f.is_symlink() and f.parent.resolve(strict=True)==f.parent and os.readlink(f)==meta["target"],"native alias drift "+rel)
                if rel in X["SCRIPT_REQUIRED"] or rel.startswith("usr/libexec/banana/") and rel not in X["ELF_REQUIRED"]:
                    need("source_rel" in row,"missing exact script source archive binding")
                if "source_rel" in row:source(row,meta)
    need((X["QT_WIDGET_MARKER"] in seen)==(probe is not None),"activated marker/probe input mismatch")
    plan={"format":M["FORMAT"],"scope":M["SCOPE"],"base_source":p["base_source"],"base_clean":p["base_clean"],
          "source_archive":{"path":str(ar),"bytes":ar.stat().st_size,"sha256":a.archive_sha,"commit":a.archive_commit},
          "base_components":base,"expanded_groups":groups,"qt_widget_probe":probe}
    out=a.out
    need(out.is_absolute() and out.parent.resolve(strict=True)==out.parent and not out.exists(),"fresh plan path required")
    with out.open("x") as f:json.dump(plan,f,sort_keys=True,indent=2);f.write("\n")
    print("Exact complete plan only",len(seen),"paths, Qt Widget activation",probe is not None,R.digest(out))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("known","flycast","qt6","weston","bridge","ui","ui-receipt","archive","out"):p.add_argument("--"+n,type=Path,required=True)
    for n in ("known-sha","flycast-sha","qt6-sha","weston-sha","bridge-sha","ui-sha","ui-receipt-sha","archive-sha","archive-commit"):p.add_argument("--"+n,required=True)
    p.add_argument("--activation",type=Path);p.add_argument("--activation-sha")
    try:combine(p.parse_args())
    except (ValueError,TypeError,KeyError,OSError,RuntimeError) as e:sys.exit("Complete plan refused: "+str(e))

#!/usr/bin/env python3
"""Read-only actual packed Stage1 A/B comparison after fixed Qt probe.

This never produces an image/profile/key, changes a root, or approves a
physical/public release. A and B must be independently reviewed root-only
candidates, with the sole semantic delta being the exact Widget marker.
"""
import argparse,json,runpy,shutil,tempfile,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/"compose-current-owner-sd.py"))
R=C["R"];X=C["EXPANDED"];need=R.require
def verify_semantics(a,b):
    R.check_root(a,C["VERSION"]);R.check_root(b,C["VERSION"])
    mark=X["QT_WIDGET_MARKER"]
    sa,sb=a.semantics(),b.semantics()
    need(mark not in sa and mark in sb and set(sb)==set(sa)|{mark},"Qt activation is not exactly one new inode")
    need(all(sa[k]==sb[k] for k in sa) and a.attrs==b.attrs,"Qt activation changed unrelated packed inode/attribute")
    r=b.entries[mark]
    need(r[0]=="R" and r[2:5]==(0o444,0,0) and r[7]==0 and b.read(mark)==X["QT_WIDGET_BYTES"],
         "Qt activation marker bytes/owner/mode not exact")
    return len(sa),len(sb)
def verify(a):
    before=C["record_file"](a.before);after=C["record_file"](a.after)
    need(before!=after,"distinct actual A/B packed roots required")
    bi,ai=C["identity"](before),C["identity"](after)
    need(bi["bytes"]<=R.MAX_SLOT and ai["bytes"]<=R.MAX_SLOT,"one GiB root capacity exceeded")
    br=C["checked"](a.before_receipt,a.before_receipt_sha,8*1024**2)
    ar=C["checked"](a.after_receipt,a.after_receipt_sha,8*1024**2)
    for row,ident in ((br,bi),(ar,ai)):
        need(row.get("format")=="duolite-current-expanded-unprofiled-root-v1" and row.get("candidate_root")==ident and
             all(row.get(k) is True for k in ("root_only","no_sd_image")) and all(row.get(k) is False for k in
             ("private_ota_profile_present","physical_runtime_qualified","ota_enabled","public_distribution_approved")),
             "not exact reviewed unprofiled Stage1 root")
    need(br.get("qt_widget")=={"enabled":False,"probe_sha256":None,"candidate_sha256":None} and
         ar.get("qt_widget")=={"enabled":True,"probe_sha256":a.probe_sha,"candidate_sha256":bi["sha256"]},
         "Qt activation does not bind the exact earlier inert packed proof")
    probe=C["checked"](a.probe,a.probe_sha,2*1024**2)
    need(probe.get("candidate")==bi and probe.get("model")=="lite" and probe.get("actual_three_exit_codes")==[0,0,0] and
         probe.get("actual_qpa_trace") is True and probe.get("physical_scanout_qualified") is False and
         probe.get("physical_input_qualified") is False and probe.get("actual_device_open_attempts") is False,
         "positive private actual Qt probe mismatch")
    out=a.out.absolute()
    need(not out.exists() and out.parent.resolve(strict=True)==out.parent,"fresh comparison receipt path required")
    need(R.integer(a.pseudo_limit,4096,R.MAX_PSEUDO) and shutil.disk_usage(out.parent).free>=2*a.pseudo_limit+64*1024**2,
         "insufficient exact comparison scratch capacity")
    R.tool_version(a.unsquashfs,"unsquashfs")
    with tempfile.TemporaryDirectory(prefix=".qt-marker-compare-",dir=out.parent) as tmp:
        x=Path(tmp)/"before.pf";y=Path(tmp)/"after.pf"
        R.export_pseudo(a.unsquashfs,before,x,a.pseudo_limit);R.export_pseudo(a.unsquashfs,after,y,a.pseudo_limit)
        old_count,new_count=verify_semantics(R.Pseudo(x),R.Pseudo(y))
        need(C["identity"](before)==bi and C["identity"](after)==ai,"actual packed root changed")
    with out.open("x") as f:
        json.dump({"format":"duolite-private-qt-widget-marker-only-result-v1","scope":"actual packed root semantic readback; no profile/image/physical/public qualification",
                   "before":bi,"after":ai,"before_receipt_sha256":a.before_receipt_sha,"after_receipt_sha256":a.after_receipt_sha,
                   "probe_sha256":a.probe_sha,"exact_added_path":X["QT_WIDGET_MARKER"],"before_inodes":old_count,"after_inodes":new_count,
                   "only_exact_marker_added":True,"physical_runtime_qualified":False,"public_distribution_approved":False},f,sort_keys=True,indent=2);f.write("\n")
    print("PASS actual packed A/B only exact Qt Widget marker added; no profile or image")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("before","after","before-receipt","after-receipt","probe","out","unsquashfs"):p.add_argument("--"+n,type=Path,required=True)
    for n in ("before-receipt-sha","after-receipt-sha","probe-sha"):p.add_argument("--"+n,required=True)
    p.add_argument("--pseudo-limit",type=int,required=True)
    try:verify(p.parse_args())
    except (OSError,ValueError,TypeError,KeyError) as e:sys.exit("Qt activation readback refused: "+str(e))

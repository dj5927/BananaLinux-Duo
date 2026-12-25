# SPDX-License-Identifier: MIT
"""Actual named Weston legal notices, compare to previous actual source receipts."""
import argparse
import json
from pathlib import Path
import runpy
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
V=runpy.run_path(str(HERE/"verify-legal-input.py"))
A=runpy.run_path(str(HERE.parent/"qt6121-common-runtime/runtime-legal-audit.py"))
need=V["need"];sha=V["sha"];read=V["read"]


def audit(out):
    out=out.absolute();src=out.parent/"source";br=out.parent/"br"
    V["check"](out/".config",src,br)
    plan=out/"weston-source-plan.json";arc=out/"weston-archive-receipt.json";log=out/"weston-legal-info.log";ev=out/"evidence"
    rc=int((out/"weston-legal.exit").read_text().strip())
    need(rc==0,"actual named Weston legal did not succeed")
    initial=out/"weston-legal-initial-audit.json"
    A["audit"](SimpleNamespace(out=out,plan=plan,archive_receipt=arc,prior_qt_legal=ev/"sdk-legal.json",log=log,receipt=initial,exit_code=rc))
    actual=read(initial)
    existing=read(ev/"qt-legal.json")["notices"]
    isolated={x["path"]:{k:x[k] for k in ("bytes","sha256")} for x in read(ev/"sdk-legal.json")["notices"]}
    extra={}
    for key,row in read(ev/"actual-additional-source-notices.json")["archives"].items():
        extra.update(row["notices"])
    differences=[]
    for n,v in actual["notices"].items():
        if v!=existing.get(n) and v!=isolated.get(n):
            differences.append(n)
        if n in extra and v!=extra[n]:
            differences.append(n)
    need(not differences and set(extra)<=actual["notices"].keys(),"unreviewed actual notice identities "+str(sorted(set(differences))))
    result={**actual,"scope":"actual private named Weston headless legal only; no compile or distribution approval",
            "initial_audit_sha256":sha(initial),"prior_corrected_qt_legal_sha256":sha(ev/"qt-legal.json"),
            "additional_actual_source_notice_sha256":sha(ev/"actual-additional-source-notices.json"),
            "matched_corrected_qt_notices":sum(existing.get(k)==v for k,v in actual["notices"].items()),
            "matched_isolated_notices":sum(isolated.get(k)==v for k,v in actual["notices"].items()),
            "verified_additional_actual_notices":{k:actual["notices"][k] for k in sorted(extra)},
            "runtime_admitted":False,"physical_qualified":False}
    V["O"]["write"](out/"weston-legal-audit.json",result)
    print(json.dumps({"exit_code":rc,"actual_notice_count":len(actual["notices"]),
        "matched_corrected_qt_notices":result["matched_corrected_qt_notices"],
        "matched_isolated_notices":result["matched_isolated_notices"],
        "verified_additional_actual_notices":len(extra),"errors":actual["errors"],"warnings":actual["warnings"],
        "legal_sha256":sha(out/"weston-legal-audit.json")},sort_keys=True))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("out",type=Path);a=p.parse_args()
    try:audit(a.out)
    except (OSError,ValueError,KeyError,TypeError) as e:p.exit(1,"Weston actual legal refused: "+str(e)+"\n")


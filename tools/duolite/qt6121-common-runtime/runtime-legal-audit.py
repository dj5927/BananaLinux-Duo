# SPDX-License-Identifier: MIT
"""Review genuine named Buildroot legal-info outputs against a runtime plan.

The receipt is evidence only; legal/compile approval remains separate.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import runpy


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(p):
    require(p.is_file() and not p.is_symlink() and p.resolve() == p.absolute(), "unsafe legal input")
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(p):
    sha(p)
    return json.loads(p.read_text())


def audit(a):
    plan, prior, archives = (read(p) for p in (a.plan, a.prior_qt_legal, a.archive_receipt))
    require(archives.get("plan_sha256") == sha(a.plan) and
            {k: v["sha256"] for k, v in archives["archives"].items()} == {k: v["sha256"] for k, v in plan["archives"].items()},
            "actual archive receipt does not bind this named source plan")
    root = a.out / "legal-info"
    require(root.is_dir() and root.resolve() == root.absolute() and not (root / "README").exists(),
            "not genuine scoped legal-info output")
    expected_pkgs = {n for n, p in plan["packages"].items() if p["downloads"]} | {"host-buildroot"}
    expected_notices = {"host-licenses/buildroot/COPYING"}
    for n in expected_pkgs - {"host-buildroot"}:
        p = plan["packages"][n]
        d = "host-licenses/" if n.startswith("host-") else "licenses/"
        base = (n[5:] if n.startswith("host-") else n) + "-" + p["version"] + "/"
        expected_notices.update(d + base + f for f in p["license_files"])
    reports, names = {}, []
    for name in ("manifest.csv", "host-manifest.csv"):
        p = root / name
        h = sha(p)
        with p.open(newline="", encoding="utf-8") as f:
            rows = list(csv.reader(f))
        require(rows and rows[0][0].strip().upper() == "PACKAGE", "invalid genuine legal manifest")
        for row in rows[1:]:
            n = row[0]
            names.append(("host-" if name == "host-manifest.csv" and not n.startswith("host-") else "") + n)
        reports[name] = {"sha256": h, "rows": len(rows)-1}
    notices = {}
    for directory in ("licenses", "host-licenses"):
        for p in sorted((root / directory).rglob("*")):
            require(not p.is_symlink(), "symlinked legal notice")
            if p.is_file():
                name = p.relative_to(root).as_posix()
                notices[name] = {"sha256": sha(p), "bytes": p.stat().st_size}
    prior_notices = {n["path"]: {"sha256": n["sha256"], "bytes": n["bytes"]} for n in prior["notices"]}
    backport_notice_rows={}
    if plan.get("wayland_backport_receipt_sha256"):
        bp=a.out/"runtime-wayland-backport.json"
        require(sha(bp)==plan["wayland_backport_receipt_sha256"],"actual backport source receipt changed")
        backport_tool=runpy.run_path(str(Path(__file__).resolve().with_name("wayland-backport-source.py")))
        backport=backport_tool["reviewed"](bp)
        for key,row in backport["archives"].items():
            require(plan["archives"][key].get("matched_reviewed_wayland_backport") is True and
                    archives["archives"][key]["sha256"]==row["sha256"] and
                    archives["archives"][key]["bytes"]==row["actual_archive_bytes"],"backport actual source archive receipt drift")
            for pkg in row["packages"]:
                directory="host-licenses/" if pkg.startswith("host-") else "licenses/"
                p=plan["packages"][pkg]
                require(p["version"]==row["version"] and p["licenses"]=="MIT" and p["license_files"]==["COPYING"],
                        "backport resolved license metadata changed")
                name=directory+(pkg[5:] if pkg.startswith("host-") else pkg)+"-"+row["version"]+"/COPYING"
                require(notices.get(name)=={"sha256":row["copying_sha256"],"bytes":row["copying_bytes"]},
                        "actual new Wayland COPYING differs from independently verified upstream/prior bytes")
                backport_notice_rows[name]=notices[name]
    changed_prior = sorted(n for n in notices.keys() & prior_notices.keys() if notices[n] != prior_notices[n])
    warn = root / ".warnings"
    sha(warn)
    sha(a.log)
    warnings, errors = [], []
    for body in (warn.read_text(), a.log.read_text(errors="replace")):
        for line in body.splitlines():
            line = line.strip()
            if line.startswith("WARNING:"):
                warnings.append(line)
            elif line.startswith("ERROR:"):
                errors.append(line)
    require("WARNING: the Buildroot source code has not been saved" in warnings,
            "missing genuine Buildroot legal header warning")
    missing_pkgs, extra_pkgs = sorted(expected_pkgs-set(names)), sorted(set(names)-expected_pkgs)
    missing_notices, extra_notices = sorted(expected_notices-notices.keys()), sorted(notices.keys()-expected_notices)
    duplicate_packages = len(names) != len(set(names))
    result = {"scope": "actual combined named runtime legal-info; no distribution or compile approval", "exit_code": a.exit_code,
              "plan_sha256": sha(a.plan), "archive_receipt_sha256": sha(a.archive_receipt), "log_sha256": sha(a.log),
              "manifest_reports": reports, "notices": notices, "matched_prior_notice_count": len(notices.keys() & prior_notices.keys()),
              "changed_prior_notices": changed_prior, "duplicate_packages": duplicate_packages, "errors": errors,
              "warnings": sorted(set(warnings)), "missing_packages": missing_pkgs, "extra_packages": extra_pkgs,
              "missing_notices": missing_notices, "extra_notices": extra_notices,
              "compile_approved": False, "distribution_approved": False}
    if backport_notice_rows:
        result["wayland_backport_receipt_sha256"]=plan["wayland_backport_receipt_sha256"]
        result["wayland_backport_notices"]=backport_notice_rows
    with a.receipt.open("x", encoding="utf-8") as f:
        json.dump(result, f, sort_keys=True, separators=(",", ":"))
        f.write("\n")
    print(json.dumps({**{k: result[k] for k in ("exit_code", "matched_prior_notice_count", "changed_prior_notices", "errors", "warnings", "missing_packages", "extra_packages", "missing_notices", "extra_notices", "duplicate_packages")},
                      "actual_notice_count": len(notices), "manifest_packages": len(names)}, sort_keys=True))
    require(a.exit_code == 0 and not any((missing_pkgs, extra_pkgs, missing_notices, extra_notices, duplicate_packages, errors, changed_prior)),
            "actual legal-info coverage or notice identity mismatch")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("out", "plan", "archive-receipt", "prior-qt-legal", "log", "receipt"):
        p.add_argument("--" + key, type=Path, required=True)
    p.add_argument("--exit-code", type=int, required=True)
    a = p.parse_args()
    try:
        audit(a)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as e:
        p.exit(1, f"runtime legal audit refused: {e}\n")


if __name__ == "__main__": main()

# SPDX-License-Identifier: MIT
"""Collect and compare actual Buildroot metadata only; never downloads/builds."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import subprocess


HERE = Path(__file__).resolve().parent
BASE = "679b9ead7620bbf193620d1ebf56f53c1764d37a"
g = runpy.run_path(str(HERE.parent / "public-build-gate.py"))
profile = runpy.run_path(str(HERE / "profile.py"))
backport_tool = runpy.run_path(str(HERE / "wayland-backport-source.py"))


def digest(obj):
    return hashlib.sha256(g["canon"](obj)).hexdigest()


def require(test, message):
    if not test:
        raise ValueError(message)


def rows(v):
    return {k: v.get(k) for k in ("version", "licenses", "license_files", "redistributable",
                                  "dependencies", "downloads", "install_target", "install_staging")}


def compare(base, actual, br, ext, prior, backport=None):
    # Report host-tool selection drift (e.g. runner CMake vs host-cmake)
    # distinctly. This metadata observation is not an admission decision.
    removed = sorted(set(base) - set(actual))
    changed = {n: {"before": rows(base[n]), "after": rows(actual[n])}
               for n in sorted(base.keys() & actual.keys()) if rows(base[n]) != rows(actual[n])}
    added = sorted(set(actual) - set(base))
    archives, errors = {}, []
    for n in added:
        v = actual[n]
        for item in v.get("downloads", []):
            name = item["source"]
            key = v["dl_dir"] + "/" + name
            require(g["TOKEN"].fullmatch(name) and g["TOKEN"].fullmatch(v["dl_dir"]), "unsafe source key")
            # The same independent upstream-only source and hash checks as
            # the isolated Qt lane. No extra URL, fetch or source approval.
            # Preserve a useful blocked observation without exposing a rejected
            # URL or pretending it is approved; review each identity separately.
            try:
                for u in item["uris"]:
                    g["origin"](u)
                sha = g["hash_declarations"](v, name, br, ext)
                require(key not in archives or archives[key]["sha256"] == sha, "added archive hash conflict")
                archives[key] = {"sha256": sha, "matches_prior_isolated_qt_metadata": prior.get(key) == sha}
                if backport_tool["match"](backport,n,v.get("version"),key,sha,item["uris"]):
                    archives[key]["matches_actual_wayland_backport"]=True
            except (OSError, ValueError):
                errors.append({"package": n, "key": key, "reason": "source origin/hash requires review"})
    require(all(n in actual for n in ("qt6base", "qt6multimedia", "qt6shadertools", "host-qt6base", "host-qt6shadertools")) and
            all(actual[n].get("version") == profile["VERSION"] for n in ("qt6base", "qt6multimedia", "qt6shadertools", "host-qt6base", "host-qt6shadertools")),
            "actual package metadata not exact Qt 6.12.1")
    require(all(n not in actual for n in ("weston", "qt6wayland", "qt6tools", "host-qt6tools")),
            "QA compositor, old QtWayland or Linguist build selected")
    return {"scope": "combined root graph observation only", "base_packages": len(base), "runtime_packages": len(actual),
            "new_packages": added, "removed_packages": removed, "changed_existing": changed,
            "added_archives": archives, "source_errors": errors,
            "actual_package_rows_sha256": digest({n: rows(v) for n, v in actual.items()}),
            "existing_graph_review_required": bool(changed or removed), "compile_approved": False,
            "runtime_admitted": False, "distribution_approved": False}


def write_new(p, data):
    require(p.parent.resolve(strict=True) == p.parent and not p.exists() and not p.is_symlink(),
            "metadata output must be new and canonical")
    with p.open("xb") as f:
        f.write(g["canon"](data) + b"\n")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--br", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--external", required=True, type=Path)
    p.add_argument("--baseline-show-info", required=True, type=Path)
    p.add_argument("--prior-isolated-qt-metadata", required=True, type=Path)
    p.add_argument("--model", required=True, choices=profile["BOARD"])
    p.add_argument("--base-config", required=True, type=Path)
    p.add_argument("--wayland-backport-receipt",type=Path)
    a = p.parse_args()
    try:
        br, out, ext = (v.resolve(strict=True) for v in (a.br, a.out, a.external))
        require(br != out and br not in out.parents and not (out / "host").exists() and
                not (out / "target").exists() and not (out / "images").exists(), "not a fresh metadata-only output")
        require(subprocess.check_output(["git", "-C", br, "rev-parse", "HEAD"], text=True).strip() == BASE,
                "wrong pinned Buildroot input")
        cfg = profile["verify"](profile["read"](a.base_config), profile["read"](out / ".config"), a.model)
        base = json.loads(profile["read"](a.baseline_show_info))
        previous = json.loads(profile["read"](a.prior_isolated_qt_metadata))
        require(previous.get("errors") == [] and isinstance(previous.get("archives"), dict) and
                previous.get("distribution_approved") is False, "invalid prior metadata witness")
        cmd = ["make", "-C", br, "O=" + str(out), "BR2_EXTERNAL=" + str(ext), "BR2_PRIMARY_SITE=", "BR2_BACKUP_SITE="]
        # The existing SM common candidate explicitly pins host-cmake. Do
        # not silently change to whatever CMake was installed on the runner.
        if a.model == "sm7750":
            cmd.append("BR2_CMAKE_CANDIDATES=")
        raw = subprocess.check_output(cmd + ["-s", "--no-print-directory", "show-info"], text=True, timeout=120)
        actual = json.loads(raw)
        write_new(out / "qt-runtime-show-info-clean-origins.json", actual)
        backport=None
        if a.wayland_backport_receipt:
            require(a.wayland_backport_receipt==out/"runtime-wayland-backport.json","wrong local backport receipt")
            backport=backport_tool["reviewed"](a.wayland_backport_receipt)
        result = compare(base, actual, br, ext.parent, previous["archives"],backport)
        if backport:
            result["wayland_backport_receipt_sha256"]=backport_tool["sha"](a.wayland_backport_receipt)
        result["config"] = cfg
        write_new(out / "qt-runtime-graph-observation-clean-origins.json", result)
        print(json.dumps({k: result[k] for k in ("scope", "base_packages", "runtime_packages", "new_packages", "removed_packages", "added_archives", "source_errors", "existing_graph_review_required", "compile_approved")}, sort_keys=True))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as e:
        p.exit(1, f"Qt combined graph observation refused: {e}\n")


if __name__ == "__main__":
    main()

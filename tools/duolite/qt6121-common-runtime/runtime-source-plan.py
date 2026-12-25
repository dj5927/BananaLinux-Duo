# SPDX-License-Identifier: MIT
"""Exact named Qt/Mesa closure source planning and byte checks, not a build permit.

This handles ordinary source archive files only. The caller must run actual
offline legal-info and review its notices before any compile. Prior receipts
establish byte identity, not rights for the new combined target.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import runpy
import shutil


ROOTS = ("qt6base", "qt6multimedia", "qt6shadertools", "mesa3d-adreno",
         "vulkan-loader", "vulkan-tools", "xkeyboard-config")
BACKPORT_TOOL = Path(__file__).resolve().with_name("wayland-backport-source.py")


def require(test, message):
    if not test:
        raise ValueError(message)


def file_hash(p):
    require(p.is_file() and not p.is_symlink() and p.resolve() == p.absolute(), "unsafe ordinary input file")
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(p):
    file_hash(p)
    return json.loads(p.read_text())


def write(p, value):
    require(p.parent.resolve() == p.parent and not p.exists() and not p.is_symlink(), "output is not fresh")
    with p.open("x", encoding="utf-8") as f:
        json.dump(value, f, sort_keys=True, separators=(",", ":"))
        f.write("\n")


def closure(info, roots):
    seen, stack = set(), list(roots)
    while stack:
        name = stack.pop()
        if name in seen:
            continue
        require(name in info, "missing closure package " + name)
        seen.add(name)
        stack.extend(info[name].get("dependencies", []))
    require(not any(n.startswith("banana-") or n.startswith("libretro-") or n in ("linux", "weston", "host-qt6tools") for n in seen),
            "unrelated image/standalone/QA in runtime closure")
    return sorted(seen)


def legal_success(obj):
    errors = obj.get("errors")
    return obj.get("exit_code") == 0 and (errors == [] or isinstance(errors, dict) and all(v == [] for v in errors.values()))


def make_plan(a):
    g = runpy.run_path(str(a.src / "tools/duolite/public-build-gate.py"))
    info = read(a.graph)
    base = read(a.base_plan)["archives"]
    base_legal = read(a.base_legal)
    qt_archive_receipt, qt_legal = read(a.qt_archives), read(a.qt_legal)
    qt = {e["key"]: e["sha256"] for e in qt_archive_receipt["archives"]}
    require(len(qt) == len(qt_archive_receipt["archives"]) and legal_success(base_legal) and legal_success(qt_legal) and
            qt_archive_receipt.get("graph_sha256") == qt_legal.get("graph_sha256") and
            not qt_legal.get("missing_packages") and not qt_legal.get("missing_notices") and not qt_legal.get("extra_packages"),
            "missing exact successful prior legal/actual archive identity")
    roots = ROOTS + (("ffmpeg",) if a.model == "lite" and "ffmpeg" in info else ())
    backport_path = getattr(a, "wayland_backport_receipt", None)
    backport_tool = runpy.run_path(str(BACKPORT_TOOL))
    backport = None
    if backport_path:
        require(backport_path == a.output.parent / "runtime-wayland-backport.json",
                "backport receipt must be the exact local source observation")
        backport = backport_tool["reviewed"](backport_path)
    matched_backport=set()
    plan = {}
    archives = {}
    for name in closure(info, roots):
        v = info[name]
        package = {"version": v.get("version"), "licenses": v.get("licenses"), "license_files": v.get("license_files", []),
                   "dependencies": sorted(v.get("dependencies", [])), "package_type": v.get("type"), "downloads": []}
        for item in v.get("downloads", []):
            archive, sub, uris = item["source"], v["dl_dir"], item["uris"]
            require(g["TOKEN"].fullmatch(archive) and g["TOKEN"].fullmatch(sub) and archive not in (".", "..") and sub not in (".", "..") and uris,
                    "unsafe graph archive key")
            for u in uris:
                g["origin"](u)
            key = sub + "/" + archive
            sha = g["hash_declarations"](v, archive, a.br, a.src)
            is_backport=backport_tool["match"](backport,name,v.get("version"),key,sha,uris)
            require((base.get(key) == sha or qt.get(key) == sha or is_backport) and
                    not (key in base and base[key] != sha) and not (key in qt and qt[key] != sha),
                    "unreviewed source archive identity " + key)
            require(key not in archives or archives[key]["sha256"] == sha, "archive hash collision " + key)
            entry = {"sha256": sha,
                     "matched_prior_base": base.get(key) == sha,
                     "matched_prior_qt_actual": qt.get(key) == sha,
                     "origins": uris}
            if is_backport:
                require(package["licenses"]=="MIT" and package["license_files"]==["COPYING"],
                        "changed Wayland backport license declaration")
                entry["matched_reviewed_wayland_backport"]=True
                matched_backport.add(key)
            archives[key] = entry
            package["downloads"].append(key)
        plan[name] = package
    result = {"scope": "named common Qt runtime source plan only", "model": a.model, "roots": roots,
              "graph_file_sha256": file_hash(a.graph), "base_plan_sha256": file_hash(a.base_plan),
              "base_legal_sha256": file_hash(a.base_legal), "qt_archive_receipt_sha256": file_hash(a.qt_archives),
              "qt_legal_sha256": file_hash(a.qt_legal), "packages": plan, "archives": archives,
              "compile_approved": False, "distribution_approved": False}
    if backport:
        require(matched_backport==set(backport_tool["RELEASES"]) and
                all(plan[n]["version"]=="1.25.0" for n in ("host-wayland","wayland")) and
                plan["wayland-protocols"]["version"]=="1.49", "incomplete exact two-archive Wayland backport")
        result["wayland_backport_receipt_sha256"]=file_hash(backport_path)
    write(a.output, result)
    print(json.dumps({"model": a.model, "packages": len(plan), "archives": len(archives), "roots": roots}, sort_keys=True))


def ordinary_root(p):
    require(p.is_dir() and p.resolve() == p.absolute(), "unsafe archive root")
    return p


def path(root, key):
    part = PurePosixPath(key)
    require(not part.is_absolute() and len(part.parts) == 2 and ".." not in part.parts and "\\" not in key,
            "unsafe relative archive key")
    result = root / key
    require(not result.is_symlink() and (not result.parent.exists() or result.parent.resolve() == result.parent),
            "unsafe archive path")
    return result


def seed(a):
    plan = read(a.plan)
    src, dest = ordinary_root(a.cache), ordinary_root(a.dl)
    require(src != dest and (a.fill_missing or not any(dest.iterdir())), "require new empty private download directory")
    missing, copied, retained = [], [], []
    for key, row in plan["archives"].items():
        to = path(dest, key)
        if to.exists():
            require(a.fill_missing and file_hash(to) == row["sha256"], "existing destination archive hash mismatch " + key)
            retained.append(key)
            continue
        old = path(src, key)
        if not old.exists():
            missing.append(key)
            continue
        require(file_hash(old) == row["sha256"], "preserved download hash mismatch " + key)
        to.parent.mkdir(exist_ok=True)
        with old.open("rb") as f, to.open("xb") as w:
            shutil.copyfileobj(f, w, length=2**20)
        require(file_hash(to) == row["sha256"], "private copied archive hash mismatch " + key)
        copied.append(key)
    targets = sorted(n + "-source" for n, p in plan["packages"].items() if any(k in missing for k in p["downloads"]))
    with a.targets.open("x", encoding="utf-8") as f:
        f.write("\n".join(targets) + ("\n" if targets else ""))
    print(json.dumps({"copied_bytes_verified": len(copied), "retained_bytes_verified": len(retained),
                      "missing_archives": missing, "missing_source_targets": targets}, sort_keys=True))


def verify(a):
    plan = read(a.plan)
    if plan.get("wayland_backport_receipt_sha256"):
        path_to_receipt=a.plan.parent/"runtime-wayland-backport.json"
        require(file_hash(path_to_receipt)==plan["wayland_backport_receipt_sha256"],"Wayland backport receipt changed")
        runpy.run_path(str(BACKPORT_TOOL))["reviewed"](path_to_receipt)
    root = ordinary_root(a.dl)
    checks = {}
    for key, row in plan["archives"].items():
        p = path(root, key)
        require(file_hash(p) == row["sha256"], "actual download mismatch " + key)
        checks[key] = {"sha256": row["sha256"], "bytes": p.stat().st_size}
    result = {"scope": "actual exact runtime closure source archive bytes only", "plan_sha256": file_hash(a.plan),
              "archives": checks, "compile_approved": False, "distribution_approved": False}
    write(a.output, result)
    print(json.dumps({"verified_archive_count": len(checks), "plan_sha256": result["plan_sha256"]}, sort_keys=True))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    plan = sub.add_parser("plan")
    plan.add_argument("--model", required=True, choices=("lite", "sm7750"))
    for key in ("src", "br", "graph", "base-plan", "base-legal", "qt-archives", "qt-legal", "output"):
        plan.add_argument("--" + key, type=Path, required=True)
    plan.add_argument("--wayland-backport-receipt",type=Path)
    s = sub.add_parser("seed")
    for key in ("plan", "cache", "dl", "targets"):
        s.add_argument("--" + key, type=Path, required=True)
    s.add_argument("--fill-missing", action="store_true", help="retain only exact hash-verified existing destination archives; never overwrite")
    v = sub.add_parser("verify")
    for key in ("plan", "dl", "output"):
        v.add_argument("--" + key, type=Path, required=True)
    a = p.parse_args()
    try:
        {"plan": make_plan, "seed": seed, "verify": verify}[a.action](a)
    except (OSError, KeyError, TypeError, ValueError) as e:
        p.exit(1, f"runtime closure source plan refused: {e}\n")


if __name__ == "__main__": main()

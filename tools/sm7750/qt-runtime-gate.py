# SPDX-License-Identifier: MIT
"""SM common Qt named-only admission, never an image/deployment permit."""
import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys


ROOTS = ("qt6base", "qt6multimedia", "qt6shadertools", "mesa3d-adreno", "vulkan-loader", "vulkan-tools", "xkeyboard-config")
BASE = "679b9ead7620bbf193620d1ebf56f53c1764d37a"


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(p):
    need(p.is_file() and not p.is_symlink() and p.resolve(strict=True) == p.absolute(), "unsafe ordinary source evidence")
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(p):
    sha(p)
    return json.loads(p.read_text())


def verify_profile(cfg, profile):
    v = profile["parse"](cfg)
    need(all(v.get(x) == "y" for x in ("BR2_aarch64", "BR2_DOWNLOAD_FORCE_CHECK_HASHES", *profile["BOARD"]["sm7750"], *profile["REQUIRED"])),
         "not exact SM common Qt runtime candidate")
    need(not any(v.get(x) == "y" for x in (*profile["BOARD"]["lite"], *profile["FORBIDDEN"],
          "BR2_LINUX_KERNEL", "BR2_TARGET_ROOTFS_SQUASHFS", "BR2_TARGET_ROOTFS_TAR")) and v.get(profile["QPA"]) == '"wayland"',
         "SM Qt candidate contains another board, firmware, compositor or image")


def verify_graph(plan, graph, helpers, g, br, src, backport_tool=None, backport=None):
    need(plan.get("scope") == "named common Qt runtime source plan only" and plan.get("model") == "sm7750" and
         plan.get("roots") == list(ROOTS) and plan.get("compile_approved") is False and plan.get("distribution_approved") is False,
         "wrong named SM Qt source plan scope")
    packages = plan["packages"]
    need(set(packages) == set(helpers["closure"](graph, ROOTS)) and "host-cmake" in packages,
         "SM Qt runtime closure must select pinned host-cmake")
    archives = {}
    for name, row in packages.items():
        v = graph[name]
        need((row["version"], row["licenses"], row["license_files"], row["dependencies"], row["package_type"]) ==
             (v.get("version"), v.get("licenses"), v.get("license_files", []), sorted(v.get("dependencies", [])), v.get("type")),
             "observed package recipe metadata changed for " + name)
        downloads = []
        for item in v.get("downloads", []):
            source, sub = item["source"], v["dl_dir"]
            need(g["TOKEN"].fullmatch(source) and g["TOKEN"].fullmatch(sub) and source not in (".", "..") and sub not in (".", ".."),
                 "unsafe archive source identity")
            key = sub + "/" + source
            h = g["hash_declarations"](v, source, br, src)
            plan_row = plan["archives"][key]
            bp=bool(backport and backport_tool and plan_row.get("matched_reviewed_wayland_backport") is True and
                    backport_tool["match"](backport,name,v.get("version"),key,h,item["uris"]))
            need(plan_row["sha256"] == h and plan_row["origins"] == item["uris"] and
                 (plan_row["matched_prior_base"] is True or plan_row["matched_prior_qt_actual"] is True or bp),
                 "unreviewed archive identity")
            for u in item["uris"]:
                g["origin"](u)
            need(key not in archives or archives[key] == h, "archive conflict")
            archives[key] = h
            downloads.append(key)
        need(row["downloads"] == downloads, "runtime archive roster drift")
    need(archives == {k: v["sha256"] for k, v in plan["archives"].items()}, "unreviewed extra runtime archives")
    return archives


def gate(mode, config, source, buildroot, reviewed_sha=None):
    cfg, src, br = (Path(p).absolute() for p in (config, source, buildroot))
    out = cfg.parent
    need(cfg.name == ".config" and out.name == "sm7750" and src == out.parent / "source" and br == out.parent / "br" and
         all(p.resolve(strict=True) == p for p in (cfg, src, br)), "not a separate canonical SM Qt source/output/buildroot workspace")
    need(subprocess.check_output(["git", "-C", br, "rev-parse", "HEAD"], text=True).strip() == BASE, "wrong pinned Buildroot")
    scripts = src / "tools/duolite/qt6121-common-runtime"
    profile = runpy.run_path(str(scripts / "profile.py"))
    helpers = runpy.run_path(str(scripts / "runtime-source-plan.py"))
    g = runpy.run_path(str(src / "tools/duolite/public-build-gate.py"))
    verify_profile(cfg.read_text(), profile)
    obs_path = out / "qt-runtime-graph-observation-clean-origins.json"
    graph_path = out / "qt-runtime-show-info-clean-origins.json"
    plan_path = out / "runtime-source-plan.json"
    arch_path = out / "runtime-archive-receipt.json"
    obs, graph, plan, arch = (read(p) for p in (obs_path, graph_path, plan_path, arch_path))
    need(obs["config"]["model"] == "sm7750" and obs["config"]["resolved_config_sha256"] == sha(cfg) and
         obs["source_errors"] == [] and obs["removed_packages"] == [] and
         plan["graph_file_sha256"] == sha(graph_path) and arch["plan_sha256"] == sha(plan_path), "wrong config, graph or actual source observation")
    bp_tool,backport=None,None
    if plan.get("wayland_backport_receipt_sha256"):
        bp=out/"runtime-wayland-backport.json"
        need(sha(bp)==plan["wayland_backport_receipt_sha256"]==obs["wayland_backport_receipt_sha256"],
             "actual SM Qt Wayland backport source observation changed")
        bp_tool=runpy.run_path(str(scripts/"wayland-backport-source.py"))
        backport=bp_tool["reviewed"](bp)
    actual = verify_graph(plan, graph, helpers, g, br, src, bp_tool, backport)
    need(actual == {k: v["sha256"] for k, v in arch["archives"].items()} and arch["compile_approved"] is False,
         "actual source archive receipt changed")
    for key, v in arch["archives"].items():
        p = out / "dl" / key
        need(sha(p) == v["sha256"] and p.stat().st_size == v["bytes"], "actual runtime archive bytes changed")
    if mode == "legal":
        need(reviewed_sha is None, "legal-only scope")
    elif mode == "compile":
        need(isinstance(reviewed_sha, str) and re.fullmatch(r"[0-9a-f]{64}", reviewed_sha), "exact independently reviewed legal SHA required")
        r = runpy.run_path(str(scripts / "run-package-compile.py"))
        need(r["reviewed"](out, reviewed_sha) == list(ROOTS), "actual SM Qt reviewed legal result mismatch")
    else:
        raise ValueError("unknown qualification goal")
    print("PASS")


if __name__ == "__main__":
    try:
        need(len(sys.argv) in (5, 6), "wrong gate arguments")
        gate(*sys.argv[1:])
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as e:
        print("REFUSED: " + str(e), file=sys.stderr)
        sys.exit(1)

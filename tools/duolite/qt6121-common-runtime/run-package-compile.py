# SPDX-License-Identifier: MIT
"""Bounded named runtime package compile after reviewed genuine legal output.

Use only in a fresh native private work tree, unprivileged and network-isolated.
Never builds or finalizes a rootfs image and never creates runtime admission.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import signal
import shutil
import subprocess
import time
import runpy


MIN_DISK = 40 * 1024**3
MIN_MEM_KIB = 5 * 1024**2
ROOTS = ("qt6base", "qt6multimedia", "qt6shadertools", "mesa3d-adreno", "vulkan-loader", "vulkan-tools", "xkeyboard-config")


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(p):
    need(p.is_file() and not p.is_symlink() and p.resolve() == p.absolute(), "unsafe build evidence input")
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(p):
    sha(p)
    return json.loads(p.read_text())


def resources(path):
    available = [int(l.split()[1]) for l in Path("/proc/meminfo").read_text().splitlines() if l.startswith("MemAvailable:")]
    return len(available) == 1 and available[0] >= MIN_MEM_KIB and shutil.disk_usage(path).free >= MIN_DISK


def reviewed(out, expected_legal):
    legal_path = out / "runtime-legal-audit.json"
    need(sha(legal_path) == expected_legal, "not the independently reviewed legal receipt")
    plan_path, arch_path = (out / s for s in ("runtime-source-plan.json", "runtime-archive-receipt.json"))
    plan, arch, legal = (read(p) for p in (plan_path, arch_path, legal_path))
    observation = read(out / "qt-runtime-graph-observation-clean-origins.json")
    need(plan["roots"] in (list(ROOTS), list(ROOTS) + ["ffmpeg"]) and
         observation["config"]["resolved_config_sha256"] == sha(out / ".config") and
         plan["graph_file_sha256"] == sha(out / "qt-runtime-show-info-clean-origins.json") and
         arch["plan_sha256"] == legal["plan_sha256"] == sha(plan_path) and legal["archive_receipt_sha256"] == sha(arch_path),
         "source/legal graph identity drift")
    if plan.get("wayland_backport_receipt_sha256"):
        p=out/"runtime-wayland-backport.json"
        need(sha(p)==plan["wayland_backport_receipt_sha256"]==observation["wayland_backport_receipt_sha256"]==
             legal["wayland_backport_receipt_sha256"] and len(legal["wayland_backport_notices"])==3,
             "exact reviewed new Wayland source/legal identity drift")
        bp=runpy.run_path(str(Path(__file__).resolve().with_name("wayland-backport-source.py")))["reviewed"](p)
        for key,row in bp["archives"].items():
            need(plan["archives"][key]["matched_reviewed_wayland_backport"] is True and
                 arch["archives"][key]=={"sha256":row["sha256"],"bytes":row["actual_archive_bytes"]},
                 "exact new Wayland archive evidence drift")
    need(legal["exit_code"] == 0 and not any(legal[k] for k in ("errors", "missing_packages", "extra_packages", "missing_notices", "extra_notices", "changed_prior_notices", "duplicate_packages")),
         "incomplete actual named legal witness")
    need(legal["compile_approved"] is False and legal["distribution_approved"] is False,
         "invalid evidence scope")
    need(legal["log_sha256"] == sha(out / "runtime-legal-info.log"), "actual legal log changed")
    for name, v in legal["manifest_reports"].items():
        need(name in ("manifest.csv", "host-manifest.csv") and sha(out / "legal-info" / name) == v["sha256"], "manifest changed")
    for name, v in legal["notices"].items():
        p = out / "legal-info" / name
        need(p.is_relative_to(out / "legal-info") and sha(p) == v["sha256"] and p.stat().st_size == v["bytes"], "notice changed")
    dl = out / "dl"
    need({k: v["sha256"] for k, v in arch["archives"].items()} == {k: v["sha256"] for k, v in plan["archives"].items()}, "archive roster changed")
    for name, v in arch["archives"].items():
        p = dl / name
        need(p.is_relative_to(dl) and sha(p) == v["sha256"] and p.stat().st_size == v["bytes"], "source archive changed")
    return list(plan["roots"])


def run(a):
    out, br, src = (p.resolve(strict=True) for p in (a.out, a.br, a.source))
    cpus = {int(n) for n in a.cpus.split(",")}
    need(len(cpus) == 2 and os.getuid() != 0 and os.readlink("/proc/self/ns/net") != a.parent_netns and set(os.sched_getaffinity(0)) == cpus,
         "require unprivileged offline namespace and exactly two explicitly allocated cores")
    need(a.ack_private_compile and out not in (src, br) and not (out / "runtime-compile.log").exists() and not (out / "runtime-compile.exit").exists(),
         "separate new owner runtime package compile only")
    need(resources(out), "insufficient build memory/disk")
    roots = reviewed(out, a.reviewed_legal_sha256)
    need(subprocess.check_output(["git", "-C", br, "rev-parse", "HEAD"], text=True).strip() == "679b9ead7620bbf193620d1ebf56f53c1764d37a", "Buildroot pin drift")
    cmd = ["make", "-C", str(br), "O=" + str(out), "BR2_EXTERNAL=" + str(src / "buildroot"),
           "BR2_DL_DIR=" + str(out / "dl"), "BR2_CCACHE_DIR=" + str(out / "ccache"), "BR2_PRIMARY_SITE=", "BR2_BACKUP_SITE=",
           "BR2_JLEVEL=2", "-j2"]
    if read(out / "runtime-source-plan.json")["model"] == "sm7750":
        need(roots == list(ROOTS), "wrong SM named runtime closure")
        cmd += ["BR2_CMAKE_CANDIDATES=", "SM7750_QT_RUNTIME_OPT_IN=reviewed-private-package-compile-v1",
                "SM7750_QT_REVIEWED_LEGAL_SHA256=" + a.reviewed_legal_sha256, "sm7750-common-qt-runtime-compile"]
    else:
        cmd += roots
    with (out / "runtime-compile.log").open("x", encoding="utf-8") as log:
        proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            while proc.poll() is None:
                if not resources(out):
                    log.write("\nQt runtime package compile stopped: resource guard\n")
                    log.flush()
                    os.killpg(proc.pid, signal.SIGTERM)
                    try:
                        proc.wait(30)
                    except subprocess.TimeoutExpired:
                        os.killpg(proc.pid, signal.SIGKILL)
                        proc.wait()
                    break
                time.sleep(15)
            code = proc.wait()
        except BaseException:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGTERM)
                proc.wait()
            raise
    with (out / "runtime-compile.exit").open("x") as f:
        f.write(str(code) + "\n")
    return code


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("out", "br", "source"):
        p.add_argument("--" + key, type=Path, required=True)
    p.add_argument("--parent-netns", required=True)
    p.add_argument("--reviewed-legal-sha256", required=True)
    p.add_argument("--cpus", required=True, help="exact previously allocated two CPU numbers, comma separated")
    p.add_argument("--ack-private-compile", action="store_true")
    a = p.parse_args()
    try:
        p.exit(run(a))
    except (OSError, KeyError, TypeError, ValueError, subprocess.SubprocessError) as e:
        p.exit(1, f"private Qt package compile refused: {e}\n")


if __name__ == "__main__": main()

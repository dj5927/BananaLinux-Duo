#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Isolated, exact-source Lite OpenSSL CLI package witness, not image admission."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import stat
import subprocess
import time

BR = "679b9ead7620bbf193620d1ebf56f53c1764d37a"
BASE = "7343c6f9dc88de9c15a904127b3c3ba245c36f00"
MIN_DISK = 40 * 1024**3
MIN_MEM = 5 * 1024**2


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(f):
    need(f.is_file() and not f.is_symlink() and f.resolve() == f.absolute(), "noncanonical ordinary input")
    with f.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def row(f):
    return {"sha256": sha(f), "bytes": f.stat().st_size}


def load(f):
    sha(f)
    return json.loads(f.read_bytes())


def write(f, v):
    with f.open("x") as stream:
        stream.write(json.dumps(v, sort_keys=True, separators=(",", ":")) + "\n")


def memory_ok(p):
    m = re.search(r"^MemAvailable:\s+(\d+) kB$", Path("/proc/meminfo").read_text(), re.M)
    return m and int(m.group(1)) >= MIN_MEM and shutil.disk_usage(p).free >= MIN_DISK


def guarded(cmd, out, log, result):
    need(memory_ok(out) and not log.exists() and not result.exists(), "resources or fresh output unavailable")
    with log.open("x") as f:
        proc = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            while proc.poll() is None:
                if not memory_ok(out):
                    f.write("\nInsufficient local resource budget: stopping owned process group.\n")
                    f.flush()
                    os.killpg(proc.pid, signal.SIGTERM)
                    try: proc.wait(30)
                    except subprocess.TimeoutExpired:
                        os.killpg(proc.pid, signal.SIGKILL)
                    break
                time.sleep(10)
            code = proc.wait()
        except BaseException:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGTERM)
                proc.wait()
            raise
    with result.open("x") as f:
        f.write(str(code) + "\n")
    need(code == 0, "actual package command failed; read its preserved log")


def config(path):
    result = {}
    for line in path.read_text().splitlines():
        if re.match(r"BR2_\w+=", line):
            k, v = line.split("=", 1); result[k] = v
        elif re.fullmatch(r"# BR2_\w+ is not set", line):
            result[line.split()[1]] = "n"
    return result


def verify_source(base, source, br):
    identity = load(base / "witness-source-identity.json")
    inventory = base / "witness-source-inventory.json"
    need(identity["commit"] == BASE and identity["source_inventory_sha256"] == sha(inventory), "old actual source identity mismatch")
    expected = load(inventory)
    names = set()
    for name, mode, digest in expected:
        f = source / name
        need(f.is_relative_to(source) and ".." not in Path(name).parts, "unsafe source path")
        if mode == "120000":
            need(f.is_symlink() and hashlib.sha256(os.readlink(f).encode()).hexdigest() == digest, "source link drift: " + name)
        else:
            need(mode in ("100644", "100755") and f.is_file() and not f.is_symlink() and sha(f) == digest and
                 bool(f.stat().st_mode & stat.S_IXUSR) == (mode == "100755"), "source byte/mode drift: " + name)
        names.add(name)
    # The prior witness separately records workflows and excludes its own
    # repository build-lock. Verify these exact known exclusions too.
    omitted = dict(identity["workflow_sha256"])
    # The exact 7343c6 Git archive contains the excluded public-build-lock;
    # the prior native witness intentionally omitted it from its staged tree.
    # This hash is identification only, never a compile or release permit.
    omitted["tools/duolite/public-build-lock.json"] = "2cfa1e2ffc168e19f27a61d4f88862b387164d0e3d3bd64e40990bc2f20f743f"
    for name, digest in omitted.items():
        need(name not in names and sha(source / name) == digest, "excluded review metadata drift: " + name)
    actual = {f.relative_to(source).as_posix() for f in source.rglob("*") if f.is_symlink() or f.is_file()}
    need(actual == names | set(omitted), "source inventory contains extra/missing paths")
    need(subprocess.check_output(["git", "-C", str(br), "rev-parse", "HEAD"], text=True).strip() == BR and
         not subprocess.check_output(["git", "-C", str(br), "status", "--porcelain"], text=True).strip(),
         "Buildroot source pin or clean state changed")
    return identity["source_inventory_sha256"]


def closure(graph, root):
    seen = set()
    def visit(name):
        if name in seen: return
        need(name in graph, "missing dependency")
        seen.add(name)
        for dep in graph[name]["dependencies"]: visit(dep)
    visit(root)
    return sorted(seen)


def common(a):
    base, out, br, source = [p.resolve(strict=True) for p in (a.baseline, a.out, a.br, a.source)]
    need(os.getuid() != 0 and set(os.sched_getaffinity(0)) == {10, 11} and
         os.readlink("/proc/self/ns/net") != a.parent_netns and out.parent != base and
         out not in (base, br, source), "separate unprivileged offline native worker on cores10–11 required")
    need(memory_ok(out), "low resource budget")
    cmd = ["make", "-C", str(br), "O=" + str(out), "BR2_EXTERNAL=" + str(source / "buildroot"),
           "BR2_DL_DIR=" + str(out / "dl"), "BR2_CCACHE_DIR=" + str(out / "ccache"), "BR2_PRIMARY_SITE=", "BR2_BACKUP_SITE="]
    return base, out, br, source, cmd


def prepare(a):
    base, out, br, source, cmd = common(a)
    inv = verify_source(base, source, br)
    baseline = base / "out/.config"
    old = config(baseline)
    need(old["BR2_PACKAGE_LIBOPENSSL_BIN"] == "n" and old["BR2_PACKAGE_LIBOPENSSL"] == "y" and old["BR2_PACKAGE_OPENSSL"] == "y",
         "old Lite profile must intentionally lack OpenSSL CLI")
    fragment = a.fragment
    need(fragment.is_file() and not fragment.is_symlink() and
         [line.strip() for line in fragment.read_text().splitlines() if line.strip() and not line.startswith("#")] ==
         ["BR2_PACKAGE_OPENSSL=y", "BR2_PACKAGE_LIBOPENSSL=y", "BR2_PACKAGE_LIBOPENSSL_BIN=y"],
         "only explicit reviewed CLI feature permitted")
    with (out / ".config").open("x") as stream:
        stream.write(baseline.read_text().replace("# BR2_PACKAGE_LIBOPENSSL_BIN is not set", "BR2_PACKAGE_LIBOPENSSL_BIN=y"))
    guarded(cmd + ["olddefconfig"], out, out / "config.log", out / "config.exit")
    current = config(out / ".config")
    changed = {k: (old.get(k), current.get(k)) for k in old.keys() | current.keys() if old.get(k) != current.get(k)}
    need(set(changed) == {"BR2_EXTERNAL_BANANA_PATH", "BR2_PACKAGE_LIBOPENSSL_BIN"} and current["BR2_PACKAGE_LIBOPENSSL_BIN"] == "y",
         "unexpected configuration delta: " + repr(changed))
    output = subprocess.check_output(cmd + ["-s", "--no-print-directory", "show-info"], text=True, timeout=120)
    graph = json.loads(output)
    previous = load(base / "show-info.json")
    # Only the external source/execution roots differ in graph path metadata.
    def normalized(g, root):
        return json.loads(json.dumps(g, sort_keys=True).replace(str(root / "source"), "@SRC@").replace(str(root / "out"), "@OUT@"))
    prev = normalized(previous, base)
    new = json.loads(json.dumps(graph, sort_keys=True).replace(str(source), "@SRC@").replace(str(out), "@OUT@"))
    # The previous full seven-SA witness selected its locally verified
    # ARMSX2 source-cache transport. This CLI-only closure must never fetch
    # it; the new source tree reports the default source-cache location.
    # Require precisely that isolated transport-only difference, not a
    # changed ARMS source archive or dependency (or any other package).
    delta = sorted(k for k in prev.keys() | new.keys() if prev.get(k) != new.get(k))
    transport_delta = {}
    if delta == ["banana-armsx2"]:
        old_downloads = prev["banana-armsx2"]["downloads"]
        new_downloads = new["banana-armsx2"]["downloads"]
        old_uri = "file+file://" + str(base / "armsx2-source-cache")
        new_uri = "file+file://@SRC@/buildroot/package/banana-armsx2/source-cache"
        need(len(old_downloads) == len(new_downloads) == 1 and
             old_downloads[0]["source"] == new_downloads[0]["source"] and
             old_downloads[0]["uris"] == [old_uri] and new_downloads[0]["uris"] == [new_uri],
             "unexpected unrelated ARMSX2 transport delta")
        transport_delta = {"banana-armsx2": [old_downloads, new_downloads]}
        new["banana-armsx2"]["downloads"] = old_downloads
    need(prev == new, "unexpected package graph delta: " + repr(delta))
    write(out / "show-info.json", graph)
    packages = closure(graph, "libopenssl")
    need(len(packages) == 16 and "banana-armsx2" not in packages and graph["libopenssl"]["version"] == "3.6.2" and graph["libopenssl"]["licenses"] == "Apache-2.0",
         "wrong pinned named package closure")
    prior_plan = load(base / "seven-plan.json")
    prior_legal = load(base / "gpu-sa-integrated-legal.json")
    need(prior_legal["exit_code"] == 0 and not any(prior_legal["errors"].values()), "prior actual base legal witness incomplete")
    archives = {}
    for name in packages:
        for download in graph[name].get("downloads", []):
            n = graph[name]["dl_dir"] + "/" + download["source"]
            inp = base / "dl" / n
            need(inp.is_relative_to(base / "dl") and row(inp)["sha256"] == prior_plan["archives"][n],
                 "source archive drift: " + n)
            target = out / "dl" / n
            target.parent.mkdir(parents=True, exist_ok=True)
            with inp.open("rb") as f, target.open("xb") as w: shutil.copyfileobj(f, w)
            archives[n] = row(target)
            need(archives[n] == row(inp), "copy changed verified source bytes")
    need(len(archives) == 9, "wrong named archive closure")
    plan = {"scope": "private CLI source/legal observation only", "base_commit": BASE, "buildroot_commit": BR,
            "source_inventory_sha256": inv, "base_graph_sha256": sha(base / "show-info.json"),
            "base_source_plan_sha256": sha(base / "seven-plan.json"),
            "base_legal_sha256": sha(base / "gpu-sa-integrated-legal.json"),
            "config_sha256": sha(out / ".config"), "config_delta": changed, "graph_sha256": sha(out / "show-info.json"),
            "fragment_sha256": sha(fragment), "graph_packages": len(graph), "unrelated_transport_delta": transport_delta,
            "named_packages": packages, "archives": archives,
            "compile_approved": False, "distribution_approved": False}
    write(out / "source-plan.json", plan)
    guarded(cmd + ["-j1", "legal-info-prepare", "libopenssl-all-legal-info"], out, out / "legal-info.log", out / "legal.exit")
    audit_legal(a)


def audit_legal(a):
    base, out, br, source, _ = common(a)
    plan = load(out / "source-plan.json")
    need(plan["source_inventory_sha256"] == verify_source(base, source, br) and
         plan["config_sha256"] == sha(out / ".config") and plan["graph_sha256"] == sha(out / "show-info.json") and
         plan["base_source_plan_sha256"] == sha(base / "seven-plan.json") and
         plan["base_legal_sha256"] == sha(base / "gpu-sa-integrated-legal.json") and
         plan["fragment_sha256"] == sha(a.fragment) and (out / "legal.exit").read_text().strip() == "0",
         "actual unchanged named source plan/exit evidence required")
    for name, v in plan["archives"].items(): need(row(out / "dl" / name) == v, "actual archive changed")
    old_legal = base / "out/legal-info"
    legal_dir = out / "legal-info"
    notices, manifests, expected_notices = {}, {}, set()
    for folder in ("licenses", "host-licenses"):
        for f in sorted((legal_dir / folder).rglob("*")):
            if f.is_file():
                key = f.relative_to(legal_dir).as_posix()
                notices[key] = row(f)
                need(row(old_legal / key) == notices[key], "new legal notice differs from actual reviewed base: " + key)
    need(notices["licenses/libopenssl-3.6.2/LICENSE.txt"]["sha256"] ==
         "7d5450cb2d142651b8afa315b5f238efc805dad827d91ba367d8516bc9d49e7a",
         "wrong actual OpenSSL Apache notice bytes")
    for name in ("manifest.csv", "host-manifest.csv"):
        def rows(f):
            with f.open() as stream:
                return [tuple(v) for v in csv.reader(stream)]
        seen = rows(legal_dir / name)
        old_rows = rows(old_legal / name)
        need(seen[0] == old_rows[0] and set(seen[1:]).issubset(set(old_rows[1:])) and len(seen[1:]) == len(set(seen[1:])),
             "manifest drift or duplicates")
        expected_names = {"libopenssl", "libzlib", "toolchain-external-bootlin"} if name == "manifest.csv" else {
            "buildroot", "ccache", "blake3", "pkgconf", "hiredis", "xxhash", "zstd"}
        need({v[0] for v in seen[1:]} == expected_names and len(seen[1:]) == len(expected_names), "missing/extra named legal package")
        for package, version, _license, files, *_ in seen[1:]:
            folder = "licenses" if name == "manifest.csv" else "host-licenses"
            sub = package if package == "buildroot" else package + "-" + version
            expected_notices.update(folder + "/" + sub + "/" + f for f in files.split())
        manifests[name] = {**row(legal_dir / name), "rows": len(seen) - 1}
    need(set(notices) == expected_notices and len(notices) == 14, "missing/extra actual named notice")
    log = (out / "legal-info.log").read_text()
    # Named legal-info-prepare plus package-all-legal-info does not run the
    # unrelated global README recipe. Audit its actual output and warnings.
    readme = (legal_dir / "README").read_text() if (legal_dir / "README").exists() else ""
    errors = [line for line in (log + "\n" + readme).splitlines() if re.search(r"(?i)\b(error|failed)\b", line) and "exit-on-error" not in line]
    need(not errors, "actual named legal log errors: " + repr(errors[:5]))
    receipt = {"scope": "actual named CLI legal witness only", "plan_sha256": sha(out / "source-plan.json"),
               "exit_code": 0, "log_sha256": sha(out / "legal-info.log"), "notices": notices,
               "manifests": manifests, "warnings": sorted(set(line for line in (log + "\n" + readme).splitlines() if "WARNING:" in line)),
               "errors": [], "compile_approved": False, "distribution_approved": False}
    write(out / "legal-audit.json", receipt)
    print("OpenSSL CLI exact unchanged package graph / actual source-and-legal witness:", sha(out / "legal-audit.json"))


def compile_package(a):
    base, out, br, source, cmd = common(a)
    need(a.ack_private_compile and sha(out / "legal-audit.json") == a.reviewed_legal_sha256, "independent reviewed CLI legal witness required")
    plan, legal = load(out / "source-plan.json"), load(out / "legal-audit.json")
    need(plan["source_inventory_sha256"] == verify_source(base, source, br) and plan["config_sha256"] == sha(out / ".config") and
         plan["graph_sha256"] == sha(out / "show-info.json") and legal["plan_sha256"] == sha(out / "source-plan.json") and
         legal["log_sha256"] == sha(out / "legal-info.log") and legal["exit_code"] == 0 and not legal["errors"], "CLI source/legal witness changed")
    for name, v in plan["archives"].items(): need(row(out / "dl" / name) == v, "archive changed")
    for name, v in legal["notices"].items(): need(row(out / "legal-info" / name) == v, "notice changed")
    for name, v in legal["manifests"].items(): need(row(out / "legal-info" / name) == {k: v[k] for k in ("bytes", "sha256")}, "manifest changed")
    guarded(cmd + ["BR2_JLEVEL=2", "-j2", "libopenssl"], out, out / "compile.log", out / "compile.exit")
    candidate = out / "target/usr/bin/openssl"
    need(candidate.is_file() and not candidate.is_symlink() and candidate.stat().st_mode & stat.S_IXUSR, "actual target CLI missing")
    print("Actual named private CLI build complete (not admitted to root):", row(candidate))


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("action", choices=("prepare", "audit-legal", "compile"))
    for name in ("baseline", "out", "br", "source", "fragment"):
        a.add_argument("--" + name, required=True, type=Path)
    a.add_argument("--parent-netns", required=True)
    a.add_argument("--reviewed-legal-sha256")
    a.add_argument("--ack-private-compile", action="store_true")
    try:
        args = a.parse_args()
        {"prepare": prepare, "audit-legal": audit_legal, "compile": compile_package}[args.action](args)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as e:
        a.exit(1, "Private OpenSSL CLI witness refused: " + str(e) + "\n")

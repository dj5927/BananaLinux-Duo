#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Actual owner-local AArch64 CLI and preserved-root provider/QEMU fixture audit."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import tempfile


def need(ok, msg):
    if not ok: raise ValueError(msg)


def record(f):
    need(f.is_file() and not f.is_symlink() and f.resolve() == f.absolute(), "ordinary exact file required")
    with f.open("rb") as stream: h = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"bytes": f.stat().st_size, "sha256": h}


def resolve(root, rel):
    seg, stack, links = list(PurePosixPath(rel).parts), [], 0
    need(seg and not rel.startswith("/"), "target-relative path required")
    while seg:
        token = seg.pop(0)
        if token in ("", "."): continue
        if token == "..":
            need(stack, "target symlink escaped root")
            stack.pop(); continue
        f = root.joinpath(*stack, token)
        if f.is_symlink():
            links += 1; need(links <= 40, "target symlink cycle")
            dest = PurePosixPath(os.readlink(f))
            if dest.is_absolute(): stack = []; seg = list(dest.parts[1:]) + seg
            else: seg = list(dest.parts) + seg
        else:
            f.lstat()
            stack.append(token)
    f = root.joinpath(*stack)
    need(f.resolve(strict=True) == f and f.is_relative_to(root), "target path escaped root")
    return f


def provider(root, soname):
    need(re.fullmatch(r"[A-Za-z0-9_.+~-]+", soname), "invalid dynamic library name")
    candidates = set()
    for d in ("lib", "usr/lib", "lib64", "usr/lib64"):
        try: candidates.add(resolve(root, d + "/" + soname))
        except FileNotFoundError: continue
    need(len(candidates) == 1, "target provider missing or ambiguous: " + soname)
    return candidates.pop()


def elf(f):
    with f.open("rb") as stream: header = stream.read(20)
    need(header[:6] == b"\x7fELF\x02\x01" and int.from_bytes(header[18:20], "little") == 183 and
         int.from_bytes(header[16:18], "little") in (2, 3), "not AArch64 ELF: " + f.name)
    d = subprocess.check_output(["readelf", "-W", "-d", f], text=True, timeout=20)
    need(not re.findall(r"\((?:RPATH|RUNPATH)\)", d), "unexpected runtime path: " + f.name)
    deps = re.findall(r"\(NEEDED\).*?\[([^\]]+)\]", d)
    soname = re.findall(r"\(SONAME\).*?\[([^\]]+)\]", d)
    need(len(soname) <= 1 and len(deps) == len(set(deps)), "ambiguous dynamic entry")
    return {**record(f), "needed": sorted(deps), "soname": soname[0] if soname else None}


def closure(launch, root):
    direct = elf(launch)
    need({"libssl.so.3", "libcrypto.so.3", "libc.so.6"}.issubset(direct["needed"]), "actual CLI not linked to expected shared providers")
    nodes, queue = {}, list(direct["needed"])
    while queue:
        name = queue.pop()
        if name in nodes: continue
        f = provider(root, name)
        item = elf(f)
        need(item["soname"] in (None, name), "provider SONAME mismatch")
        nodes[name] = {**item, "path": f.relative_to(root).as_posix()}
        queue.extend(item["needed"])
    return direct, nodes


def exports(f):
    result = set()
    output = subprocess.check_output(["readelf", "-W", "--dyn-syms", f], text=True, timeout=30)
    for line in output.splitlines():
        fields = line.split()
        if len(fields) >= 8 and fields[0].endswith(":") and fields[4] in ("GLOBAL", "WEAK") and fields[6] != "UND":
            result.add((fields[3], fields[4], fields[5], fields[7]))
    need(result, "empty dynamic exported symbol inventory")
    return result


def fixture(cli, root, work):
    # Force old actual target provider search paths, not host libraries; run
    # the very same Ed25519 pkey/pkeyutl operations as the private OTA helper.
    runtime_paths = ":".join(str(root / d) for d in ("usr/lib", "lib", "usr/lib64", "lib64"))
    qemu = ["qemu-aarch64", "-L", str(root), "-E", "LD_LIBRARY_PATH=" + runtime_paths,
            "-E", "OPENSSL_CONF=/dev/null", "-E", "OPENSSL_MODULES=" + str(root / "usr/lib/ossl-modules")]
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": str(work)}
    def run(args, debug=False, success=True):
        cmd = qemu + (["-E", "LD_DEBUG=libs"] if debug else []) + [str(cli)] + [str(x) for x in args]
        result = subprocess.run(cmd, env=env, capture_output=True, timeout=30, cwd=work)
        need((result.returncode == 0) == success, "actual AArch64 fixture command failed: " + str(args[0]))
        return result
    result = run(["version"], debug=True)
    version = result.stdout.decode().strip()
    need(version.startswith("OpenSSL 3.6.2 ") and "Library: OpenSSL 3.6.2" in version,
         "CLI and preserved provider library version disagree")
    trace = result.stderr.decode(errors="replace")
    for name in ("libssl.so.3", "libcrypto.so.3"):
        f = provider(root, name)
        need(any("calling init:" in line and (str(root / "usr/lib" / name) in line or str(root / "lib" / name) in line or str(f) in line)
                 for line in trace.splitlines()), "QEMU did not prove actual preserved provider initialization: " + name)
    raw = work / "fixture"; raw.write_bytes(b"Banana ephemeral offline Ed25519 fixture\n")
    priv, pub, sig = work / "ephemeral-private", work / "public", work / "signature"
    run(["genpkey", "-algorithm", "ED25519", "-out", priv])
    run(["pkey", "-in", priv, "-pubout", "-out", pub])
    run(["pkeyutl", "-sign", "-inkey", priv, "-rawin", "-in", raw, "-out", sig])
    need(sig.stat().st_size == 64, "wrong target signature length")
    run(["pkeyutl", "-verify", "-pubin", "-inkey", pub, "-rawin", "-in", raw, "-sigfile", sig])
    raw.write_bytes(b"tampered fixture\n")
    run(["pkeyutl", "-verify", "-pubin", "-inkey", pub, "-rawin", "-in", raw, "-sigfile", sig], success=False)
    return {"version": version, "preserved_provider_initialization": True, "ed25519_fixture_verified": True,
            "tampered_signature_input_refused": True, "ephemeral_fixture_only": True}


def audit(a):
    out, root = a.build.resolve(strict=True), a.preserved_target.resolve(strict=True)
    need(os.getuid() != 0 and root.is_dir() and out.is_dir() and root != Path("/") and root != out / "target",
         "exact different private target roots required")
    need((out / "compile.exit").read_text().strip() == "0" and record(out / "legal-audit.json")["sha256"] == a.reviewed_legal_sha256,
         "actual approved compiled package required")
    target = out / "target"
    cli = resolve(target, "usr/bin/openssl")
    need(cli.stat().st_mode & stat.S_IXUSR, "actual target CLI not executable")
    launch, old_nodes = closure(cli, root)
    _, new_nodes = closure(cli, target)
    changes = {}
    for name in ("libssl.so.3", "libcrypto.so.3"):
        old, new = provider(root, name), provider(target, name)
        old_symbols, new_symbols = exports(old), exports(new)
        need(old_symbols == new_symbols, "preserved library ABI exports differ from new CLI provider")
        changes[name] = {"preserved": old_nodes[name], "new": new_nodes[name], "exported_abi_symbols": len(old_symbols),
                         "same_exports": True}
    output = a.output.absolute()
    need(not output.exists() and not output.is_symlink() and output.parent.resolve(strict=True) == output.parent,
         "fresh CLI private evidence output required")
    with tempfile.TemporaryDirectory(prefix=".openssl-cli-witness-", dir=output.parent) as tmp:
        work = Path(tmp)
        result = work / "result"; result.mkdir(mode=0o700)
        binary = result / "openssl"
        shutil.copyfile(cli, binary)
        binary.chmod(0o755)
        # Copy ordinary actual target bytes verbatim; no unrelated binaries or
        # newly built provider libraries are admitted to the image.
        need(record(binary) == record(cli), "target candidate copy changed")
        q = fixture(binary, root, work)
        rec = {"scope": "private actual target CLI provider/Ed25519 QEMU fixture only",
               "source_plan_sha256": record(out / "source-plan.json")["sha256"],
               "legal_sha256": a.reviewed_legal_sha256, "compile_log_sha256": record(out / "compile.log")["sha256"],
               "candidate": launch, "preserved_provider_closure": old_nodes, "provider_comparison": changes,
               "qemu": q, "replace_provider_libraries": False, "public_distribution_approved": False,
               "physical_boot_verified": False, "physical_rollback_verified": False}
        (result / "receipt.json").write_text(json.dumps(rec, sort_keys=True, separators=(",", ":")) + "\n")
        need(not output.exists(), "private output location appeared")
        result.rename(output)
    print("Actual target CLI works with exact preserved provider closure; conventional root composition review still required.")


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    for name in ("build", "preserved-target", "output"): a.add_argument("--" + name, required=True, type=Path)
    a.add_argument("--reviewed-legal-sha256", required=True)
    try: audit(a.parse_args())
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as e:
        a.exit(1, "Private CLI actual audit refused: " + str(e) + "\n")

#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compose a fresh supervised private-profile SquashFS from a reviewed Stage1 root.

Inputs/output are ordinary files on the owner Linux PC. Does not create keys,
write a device, assemble an SD, or convey physical/public OTA qualification.
Only the three exact public profile files may be added.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def module(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


R = module("owner_reconstruction", HERE / "reconstruct-owner-root.py")
P = module("private_profile_preparation", HERE / "prepare-private-ota-profile.py")
p = P.p
REVIEW = "duolite-private-owner-root-finalize-review-v1"
RESULT = "duolite-private-owner-root-finalize-result-v1"
PROFILE = {
    "private-ota-enabled": 4096,
    "private-ota-identity.json": 16384,
    "private-ota-public.pem": 4096,
}
PREFIX = "etc/banana/"


def record(path):
    path = R.regular(path)
    return {"bytes": path.stat().st_size, "sha256": R.digest(path)}


def check_stage1(path, root, stage1, source, firmware, release):
    p.need(stage1["bytes"] <= 8 * 1024**2, "oversize Stage1 receipt")
    def pairs(items):
        result = {}
        for k, v in items:
            p.need(k not in result, "duplicate Stage1 receipt field")
            result[k] = v
        return result
    raw = p.regular_bytes(path, 8 * 1024**2)
    receipt = json.loads(raw, object_pairs_hook=pairs)
    p.need(p.sha(raw) == stage1["sha256"] and type(receipt) is dict and
           receipt.get("format") == "duolite-current-expanded-unprofiled-root-v1" and
           receipt.get("version") == release and receipt.get("candidate_root") == root and
           all(receipt.get(k) is True for k in ("root_only", "no_sd_image", "private_test_routes_enabled")) and
           all(receipt.get(k) is False for k in ("private_ota_profile_present", "physical_boot_verified",
               "physical_runtime_qualified", "ota_enabled", "public_distribution_approved")),
           "not exact complete Stage1 expanded unprofiled readback")
    # The actual Stage1 receipt binds the source and every component group;
    # only it, or the precise expanded independent review, may be the combined
    # provenance receipt. The owner firmware policy is likewise Stage1-bound.
    p.need(source["sha256"] in (stage1["sha256"], receipt.get("expanded_test_review_sha256")) and
           firmware["sha256"] == receipt.get("owner_firmware_policy_sha256") and
           type(receipt.get("owner_firmware")) is dict and type(receipt.get("boot_assets")) is dict and
           type(receipt.get("expanded_source_groups")) is dict and type(receipt.get("expanded_components")) is dict,
           "combined actual source/owner firmware receipts not bound to Stage1")


def read_profile(directory, work, release, source, firmware):
    d = directory.absolute()
    p.need(d.is_dir() and not d.is_symlink() and d.resolve(strict=True) == d and
           {f.name for f in d.iterdir()} == set(PROFILE),
           "exact three public profile files required; no private key or extras")
    rows = {}
    for name, limit in PROFILE.items():
        f = d / name
        raw = p.regular_bytes(f, limit)
        p.need(stat.S_IMODE(f.stat().st_mode) == 0o444, "public profile file must be mode 0444")
        rows[PREFIX + name] = raw
    identity = p.immutable_identity(rows[PREFIX + "private-ota-identity.json"])
    key = rows[PREFIX + "private-ota-public.pem"]
    p.need(key.startswith(b"-----BEGIN PUBLIC KEY-----\n") and key.endswith(b"-----END PUBLIC KEY-----\n") and
           key.count(b"-----BEGIN ") == 1 and key.count(b"-----END ") == 1 and
           rows[PREFIX + "private-ota-enabled"] == p.MARKER,
           "non-public key material or wrong explicit private test marker")
    p.need(p.key_fingerprint(key, work) == identity["key_sha256"] and identity["release"] == release and
           identity["source_receipt_sha256"] == source["sha256"] and identity["owner_firmware_receipt_sha256"] == firmware["sha256"],
           "profile key, release or actual reviewed source/owner firmware mismatch")
    return rows


def check_unprofiled(base, release):
    R.check_root(base, release)
    marker = PREFIX + "owner-local-test-only"
    p.need(base.read(marker) == p.OWNER_MARKER and base.entries[marker][2:5] == (0o644, 0, 0) and
           PREFIX + "owner-root-incomplete" not in base.entries and
           not any(Path(name).name == "OWNER-PRIVATE-KEY.pem" for name in base.entries),
           "not the complete unprofiled owner-local root")
    for name in R.parent_paths(PREFIX + "private-ota-enabled"):
        inode = base.entries.get(name, ("",))
        p.need(inode[0] == "D" and inode[3:5] == (0, 0) and not inode[2] & 0o022,
               "unsafe private profile ancestor")
    for name in ("update-duolite-rgds", "duolite-private-ota-policy"):
        rel = "usr/libexec/banana/" + name
        inode = base.entries.get(rel, ("",))
        p.need(inode[0] == "R" and inode[2:5] == (0o755, 0, 0) and
               base.file_hash(rel) == R.digest(R.regular(ROOT / "system/rootfs" / rel)),
               "actual reviewed signed updater/helper absent or changed")
    openssl = base.entries.get("usr/bin/openssl", ("",))
    p.need(openssl[0] == "R" and openssl[2:5] == (0o755, 0, 0), "target OpenSSL CLI must be ordinary root-owned executable")
    elf = base.read("usr/bin/openssl", 16 * 1024**2)
    p.need(len(elf) > 20 and elf[:6] == b"\x7fELF\x02\x01" and int.from_bytes(elf[18:20], "little") == 183,
           "target OpenSSL CLI not AArch64 ELF")


def merge(base, rows, stamp, out):
    p.need(set(rows) == {PREFIX + name for name in PROFILE} and not set(rows) & set(base.entries),
           "profile may add only the exact three previously absent paths")
    expected = base.semantics()
    additions = []
    offset = base.data_bytes
    for path, raw in sorted(rows.items()):
        additions.append(f"{path} R {stamp} 444 0 0 {len(raw)} {offset} 0\n".encode())
        offset += len(raw)
        expected[path] = ("R", stamp, 0o444, 0, 0, len(raw), 0, p.sha(raw))
    with out.open("xb") as f:
        f.writelines(base.lines)
        f.writelines(additions)
        f.write(R.MARKER)
        with base.path.open("rb") as inp:
            inp.seek(base.data_start)
            R.hash_stream(inp, base.data_bytes, f)
        for path, raw in sorted(rows.items()):
            f.write(raw)
    merged = R.Pseudo(out)
    p.need(merged.semantics() == expected and merged.attrs == base.attrs,
           "merged profile changed original pseudo data or metadata")
    return expected


def final(a):
    p.need(sys.platform.startswith("linux") and a.ack_supervised_disposable_sd_test,
           "owner Linux PC and supervised disposable SD/backup acknowledgement required")
    candidate = R.regular(a.candidate_root)
    source, firmware = record(a.source_receipt), record(a.owner_firmware_receipt)
    root, stage1 = record(candidate), record(a.stage1_receipt)
    check_stage1(a.stage1_receipt, root, stage1, source, firmware, a.release)
    out = a.out.absolute()
    p.need(not out.exists() and not out.is_symlink() and out.parent.resolve(strict=True) == out.parent,
           "new private output directory required")
    raw = p.regular_bytes(a.review_receipt, 16384)
    p.need(p.SHA.fullmatch(a.review_sha256) and p.sha(raw) == a.review_sha256,
           "independently reviewed exact finalization receipt required")
    review = p.parse(raw)
    cap = review.get("pseudo_limit")
    p.need(R.integer(cap, 4096, R.MAX_PSEUDO) and R.integer(root["bytes"], 4096, R.MAX_SLOT),
           "invalid resource bounds")
    R.tool_version(a.unsquashfs, "unsquashfs")
    R.tool_version(a.mksquashfs, "mksquashfs")
    stamp, block, flags = R.image_info(candidate)
    p.need(shutil.disk_usage(out.parent).free >= 3 * cap + R.MAX_SLOT + 32 * 1024**2,
           "insufficient local composition disk budget")
    available = re.search(r"^MemAvailable:\s+(\d+) kB$", Path("/proc/meminfo").read_text(), re.MULTILINE)
    p.need(available and int(available.group(1)) >= 768 * 1024, "insufficient local composition memory")
    with tempfile.TemporaryDirectory(prefix=".private-ota-profile-", dir=out.parent) as tmp:
        work = Path(tmp)
        rows = read_profile(a.profile_dir, work, a.release, source, firmware)
        profile = {name: {"bytes": len(data), "sha256": p.sha(data), "mode": "0444", "uid": 0, "gid": 0}
                   for name, data in rows.items()}
        expected_review = {
            "schema": REVIEW, "board": p.BOARD, "family": p.FAMILY, "layout": p.LAYOUT,
            "mode": p.MODE, "release": a.release, "candidate_root": root,
            "stage1_receipt_sha256": stage1["sha256"], "source_receipt_sha256": source["sha256"],
            "owner_firmware_receipt_sha256": firmware["sha256"], "profile": profile,
            "pseudo_limit": cap, "public_distribution_approved": False,
            "owner_supervised_test_only": True, "backup_disposable_external_sd_confirmed": True,
            "physical_boot_verified": False, "physical_rollback_verified": False,
        }
        p.need(review == expected_review, "review does not bind exact Stage1 root, receipts, public profile and supervised-only scope")
        R.export_pseudo(a.unsquashfs, candidate, work / "base.pf", cap)
        base = R.Pseudo(work / "base.pf")
        check_unprofiled(base, a.release)
        expected = merge(base, rows, stamp, work / "merged.pf")
        (work / "empty").mkdir()
        result = work / "result"
        result.mkdir(mode=0o700)
        image = result / "rootfs.private-local-ota.squashfs"
        r = base.entries["/"]
        R.run([a.mksquashfs, work / "empty", image, "-pf", work / "merged.pf", "-noappend",
               "-exit-on-error", "-no-progress", "-comp", "lz4", "-b", str(block),
               "-processors", "1", "-mem", "128M", "-mkfs-time", str(stamp),
               "-root-time", str(r[1]), "-root-mode", format(r[2], "o"), "-root-uid", str(r[3]), "-root-gid", str(r[4])],
              R.MAX_SLOT)
        p.need(R.image_info(image) == (stamp, block, flags), "final root superblock profile changed")
        R.export_pseudo(a.unsquashfs, image, work / "result.pf", cap + 32768)
        rebuilt = R.Pseudo(work / "result.pf")
        p.need(rebuilt.semantics() == expected and rebuilt.attrs == base.attrs and
               set(rebuilt.entries) - set(base.entries) == set(rows) and
               all(rebuilt.read(name, PROFILE[name[len(PREFIX):]]) == data for name, data in rows.items()),
               "final readback changed root metadata/content or private profile")
        p.need(record(candidate) == root and record(a.stage1_receipt) == stage1 and
               record(a.source_receipt) == source and record(a.owner_firmware_receipt) == firmware and
               p.sha(p.regular_bytes(a.review_receipt, 16384)) == a.review_sha256 and
               all(p.regular_bytes(a.profile_dir / name[len(PREFIX):], PROFILE[name[len(PREFIX):]]) == data for name, data in rows.items()),
               "reviewed source or profile changed during composition")
        result_receipt = {
            "schema": RESULT, "board": p.BOARD, "family": p.FAMILY, "layout": p.LAYOUT,
            "mode": p.MODE, "release": a.release, "review_sha256": a.review_sha256,
            "stage1_root": root, "stage1_receipt_sha256": stage1["sha256"],
            "source_receipt_sha256": source["sha256"], "owner_firmware_receipt_sha256": firmware["sha256"],
            "candidate_root": record(image), "profile": profile,
            "all_original_entries_verified": len(base.entries), "all_original_xattrs_verified": len(base.attrs),
            "private_owner_local_only": True, "owner_supervised_test_only": True,
            "public_ota_enabled": False, "public_distribution_approved": False,
            "physical_boot_verified": False, "physical_rollback_verified": False,
        }
        (result / "receipt.json").write_bytes(p.canonical(result_receipt))
        (result / "PRIVATE-OWNER-ONLY.txt").write_text(
            "Private signed local update profile for supervised disposable external SD test only. "
            "No private signing key included. No physical boot/rollback or public distribution qualification. "
            "Do not upload the root or owner firmware.\n")
        p.need(not out.exists(), "output location appeared")
        result.rename(out)
    return result_receipt


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    for name in ("candidate-root", "stage1-receipt", "source-receipt", "owner-firmware-receipt",
                 "profile-dir", "review-receipt", "out", "unsquashfs", "mksquashfs"):
        a.add_argument("--" + name, type=Path, required=True)
    a.add_argument("--release", required=True)
    a.add_argument("--review-sha256", required=True)
    a.add_argument("--ack-supervised-disposable-sd-test", action="store_true")
    try:
        final(a.parse_args())
        print("Private OTA profile added to new reviewed root; no physical or public qualification.")
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as e:
        a.exit(1, "Private OTA root finalization refused: " + str(e) + "\n")

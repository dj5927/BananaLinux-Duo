#!/usr/bin/env python3
"""Ordinary synthetic SquashFS and ephemeral key tests only (no actual owner key)."""
from argparse import Namespace
from importlib.util import module_from_spec, spec_from_file_location
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
s = spec_from_file_location("finalize", HERE / "finalize-private-ota-root.py")
F = module_from_spec(s)
s.loader.exec_module(F)
p = F.p
VERSION = "0.8.0.41-beta3"


class TestFinalizer(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="private-profile-fixture-")
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)
        self.tree = self.dir / "tree"
        self.tree.mkdir()
        for path, data, mode in (
            ("etc/banana/board", b"duolite\n", 0o644),
            ("etc/banana/update-family", b"duolite-rgds-v1\n", 0o644),
            ("etc/banana/release", (VERSION + "\n").encode(), 0o644),
            ("etc/banana/owner-local-test-only", p.OWNER_MARKER, 0o644),
            ("usr/libexec/banana/duolite-private-ota-policy",
             (F.ROOT / "system/rootfs/usr/libexec/banana/duolite-private-ota-policy").read_bytes(), 0o755),
            ("usr/libexec/banana/update-duolite-rgds",
             (F.ROOT / "system/rootfs/usr/libexec/banana/update-duolite-rgds").read_bytes(), 0o755),
            ("usr/bin/openssl", b"\x7fELF\x02\x01" + b"\0" * 12 + b"\xb7\0fake-test-only", 0o755),
            ("usr/share/sentinel", b"immutable fixture data", 0o640),
        ):
            f = self.tree / path
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(data)
            f.chmod(mode)
        os.link(self.tree / "usr/share/sentinel", self.tree / "usr/share/hardlink")
        (self.tree / "usr/share/symlink").symlink_to("sentinel")
        os.setxattr(self.tree / "usr/share", "user.fixture", b"metadata")
        self.root = self.dir / "base.squashfs"
        self.mkroot()
        self.firmware = self.dir / "firmware-receipt.json"
        self.firmware.write_bytes(b'{"synthetic":"firmware receipt only"}\n')
        self.source = self.dir / "expanded-review.json"
        self.source.write_bytes(b'{"synthetic":"expanded review only"}\n')
        self.stage1 = self.dir / "stage1.json"
        self.proof = {
            "format": "duolite-current-expanded-unprofiled-root-v1", "version": VERSION,
            "candidate_root": F.record(self.root), "root_only": True, "no_sd_image": True,
            "private_test_routes_enabled": True, "private_ota_profile_present": False,
            "physical_boot_verified": False, "physical_runtime_qualified": False,
            "ota_enabled": False, "public_distribution_approved": False,
            "expanded_test_review_sha256": F.record(self.source)["sha256"],
            "owner_firmware_policy_sha256": F.record(self.firmware)["sha256"],
            "owner_firmware": {"fixture": True}, "boot_assets": {"fixture": True},
            "expanded_source_groups": {"fixture": True}, "expanded_components": {"fixture": True},
        }
        self.stage1.write_bytes(p.canonical(self.proof))
        private = self.dir / "ephemeral-fixture-key.pem"
        p.ssl(["genpkey", "-algorithm", "ED25519", "-out", str(private)])
        self.pub = p.ssl(["pkey", "-in", str(private), "-pubout"], out=True)
        work = self.dir / "fp"
        work.mkdir()
        self.identity = {"schema": p.IDENTITY_SCHEMA, "mode": p.MODE, "board": p.BOARD,
                         "family": p.FAMILY, "layout": p.LAYOUT, "release": VERSION,
                         "owner_id": "a" * 32, "key_sha256": p.key_fingerprint(self.pub, work),
                         "source_receipt_sha256": F.record(self.source)["sha256"],
                         "owner_firmware_receipt_sha256": F.record(self.firmware)["sha256"]}
        self.profile = self.dir / "profile"
        self.profile.mkdir()
        self.write_profile()
        self.review = self.dir / "review.json"
        self.args = Namespace(candidate_root=self.root, stage1_receipt=self.stage1,
                              source_receipt=self.source, owner_firmware_receipt=self.firmware,
                              profile_dir=self.profile, review_receipt=self.review,
                              out=self.dir / "final", release=VERSION,
                              unsquashfs=Path("/usr/bin/unsquashfs"), mksquashfs=Path("/usr/bin/mksquashfs"),
                              ack_supervised_disposable_sd_test=True)
        self.write_review()

    def mkroot(self):
        subprocess.run(["/usr/bin/mksquashfs", self.tree, self.root, "-noappend", "-no-progress", "-processors", "1",
                        "-all-root", "-comp", "lz4"], check=True, capture_output=True)

    def write_profile(self):
        for name, data in (("private-ota-enabled", p.MARKER), ("private-ota-public.pem", self.pub),
                           ("private-ota-identity.json", p.canonical(self.identity))):
            f = self.profile / name
            if f.exists(): f.chmod(0o644)
            f.write_bytes(data)
            f.chmod(0o444)

    def write_review(self):
        profile = {F.PREFIX + name: {"sha256": F.record(self.profile / name)["sha256"],
                   "bytes": F.record(self.profile / name)["bytes"], "mode": "0444", "uid": 0, "gid": 0}
                   for name in F.PROFILE}
        raw = p.canonical({
            "schema": F.REVIEW, "board": p.BOARD, "family": p.FAMILY, "layout": p.LAYOUT,
            "mode": p.MODE, "release": VERSION, "candidate_root": F.record(self.root),
            "stage1_receipt_sha256": F.record(self.stage1)["sha256"],
            "source_receipt_sha256": F.record(self.source)["sha256"],
            "owner_firmware_receipt_sha256": F.record(self.firmware)["sha256"],
            "profile": profile, "pseudo_limit": 1024**2, "public_distribution_approved": False,
            "owner_supervised_test_only": True, "backup_disposable_external_sd_confirmed": True,
            "physical_boot_verified": False, "physical_rollback_verified": False,
        })
        self.review.write_bytes(raw)
        self.args.review_sha256 = p.sha(raw)

    def refuse(self):
        with self.assertRaises(ValueError):
            F.final(self.args)
        self.assertFalse(self.args.out.exists())

    def test_actual_composition_readback(self):
        before = F.record(self.root)
        result = F.final(self.args)
        self.assertFalse(result["public_ota_enabled"])
        self.assertFalse(result["physical_rollback_verified"])
        self.assertEqual(F.record(self.root), before)
        self.assertEqual(result["all_original_xattrs_verified"], 1)
        self.assertEqual(set(result["profile"]), {F.PREFIX + k for k in F.PROFILE})
        out = self.args.out / "rootfs.private-local-ota.squashfs"
        self.assertEqual(F.record(out), result["candidate_root"])
        self.assertEqual(subprocess.check_output(["/usr/bin/unsquashfs", "-cat", out, "etc/banana/owner-local-test-only"]), p.OWNER_MARKER)
        with self.assertRaises(ValueError):
            F.final(self.args)

    def test_extra_key_refused(self):
        (self.profile / "OWNER-PRIVATE-KEY.pem").write_text("synthetic accidental private key")
        self.refuse()

    def test_wrong_mode_refused(self):
        (self.profile / "private-ota-enabled").chmod(0o644)
        self.refuse()

    def test_wrong_identity_source_refused_even_reviewed(self):
        self.identity["source_receipt_sha256"] = "0"*64
        self.write_profile()
        self.write_review()
        self.refuse()

    def test_wrong_key_refused_even_reviewed(self):
        self.identity["key_sha256"] = "0"*64
        self.write_profile()
        self.write_review()
        self.refuse()

    def test_already_enabled_stage1_refused_even_reviewed(self):
        self.proof["ota_enabled"] = True
        self.stage1.write_bytes(p.canonical(self.proof))
        self.write_review()
        self.refuse()

    def test_public_marker_in_stage1_root_refused_even_reviewed(self):
        (self.tree / "etc/banana/update-enabled").write_text("1")
        self.root.unlink()
        self.mkroot()
        self.proof["candidate_root"] = F.record(self.root)
        self.stage1.write_bytes(p.canonical(self.proof))
        self.write_review()
        self.refuse()

    def test_review_hash_and_ack_refused(self):
        self.args.review_sha256 = "0"*64
        self.refuse()
        self.write_review()
        self.args.ack_supervised_disposable_sd_test = False
        self.refuse()


if __name__ == "__main__":
    unittest.main()

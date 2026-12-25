# SPDX-License-Identifier: MIT
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import tempfile
import unittest


p = runpy.run_path(str(Path(__file__).with_name("runtime-source-plan.py")))


class SourcePlan(unittest.TestCase):
    def test_closure(self):
        info = {"qt6base": {"dependencies": ["host-qt6base", "zlib"]}, "host-qt6base": {}, "zlib": {}}
        self.assertEqual(p["closure"](info, ("qt6base",)), ["host-qt6base", "qt6base", "zlib"])
        for bad in ("linux", "banana-ui", "weston", "libretro-gpsp", "missing"):
            info["qt6base"]["dependencies"] = [bad]
            info[bad] = {} if bad != "missing" else None
            if bad == "missing": del info[bad]
            with self.assertRaises(ValueError): p["closure"](info, ("qt6base",))

    def test_legal_success_requires_actual_zero_no_errors(self):
        for obj in ({}, {"exit_code": 1, "errors": []}, {"exit_code": 0, "errors": ["bad"]}):
            self.assertFalse(p["legal_success"](obj))
        self.assertTrue(p["legal_success"]({"exit_code": 0, "errors": {"log": [], "readme": []}}))

    def test_seed_then_verify_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            old, new = root / "old", root / "new"
            old.mkdir(); new.mkdir()
            source = old / "dep"
            source.mkdir()
            (source / "a.tar.xz").write_bytes(b"source bytes")
            plan = root / "plan.json"
            h = hashlib.sha256(b"source bytes").hexdigest()
            plan.write_text(json.dumps({"archives": {"dep/a.tar.xz": {"sha256": h}}, "packages": {"dep": {"downloads": ["dep/a.tar.xz"]}}}))
            args = argparse.Namespace(plan=plan, cache=old, dl=new, targets=root / "targets", fill_missing=False)
            p["seed"](args)
            p["verify"](argparse.Namespace(plan=plan, dl=new, output=root / "receipt.json"))
            with self.assertRaises(ValueError): p["seed"](args)
            (new / "dep/a.tar.xz").write_bytes(b"wrong")
            args.fill_missing = True
            args.targets = root / "targets2"
            with self.assertRaises(ValueError): p["seed"](args)
            self.assertEqual((new / "dep/a.tar.xz").read_bytes(), b"wrong")

    def test_archive_path_escape_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            for value in ("/etc/passwd", "../escape", "dep/../file", "a\\b/c"):
                with self.assertRaises(ValueError): p["path"](root, value)


if __name__ == "__main__": unittest.main()

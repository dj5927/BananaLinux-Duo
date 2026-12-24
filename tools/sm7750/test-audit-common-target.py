#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
import importlib.util
from pathlib import Path
import tempfile
import unittest
spec=importlib.util.spec_from_file_location("audit",Path(__file__).with_name("audit-common-target.py"))
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
    def test_absolute_virtual_link(self):
        (self.root/"usr/lib").mkdir(parents=True);(self.root/"usr/lib/libx.so").write_text("fixture")
        (self.root/"lib").symlink_to("/usr/lib")
        self.assertEqual(a.resolve_virtual(self.root,"lib/libx.so"),self.root/"usr/lib/libx.so")
    def test_escape(self):
        (self.root/"bad").symlink_to("../../outside")
        with self.assertRaises(ValueError):a.resolve_virtual(self.root,"bad")
    def test_loop(self):
        (self.root/"loop").symlink_to("loop")
        with self.assertRaises(ValueError):a.resolve_virtual(self.root,"loop")
    def test_deny_firmware(self):
        (self.root/"lib/firmware").mkdir(parents=True);(self.root/"lib/firmware/a").touch()
        with self.assertRaises(ValueError):a.guard_tree(self.root)
    def test_deny_init(self):
        (self.root/"sbin").mkdir();(self.root/"sbin/init").symlink_to("/bin/busybox")
        with self.assertRaises(ValueError):a.guard_tree(self.root)
    def test_deny_runtime_marker(self):
        (self.root/"run").mkdir();(self.root/"run/banana-sm7750-game-runtime").touch()
        with self.assertRaises(ValueError):a.guard_tree(self.root)
    def test_synthetic_incomplete_target_denied(self):
        a.guard_tree(self.root)
        (self.root/"fake").write_bytes(b"not an elf")
        with self.assertRaises(ValueError):a.elf_head(self.root/"fake")
    def test_exact_candidate_core_count(self):self.assertEqual(len(a.CORES),14)
if __name__=="__main__":unittest.main()

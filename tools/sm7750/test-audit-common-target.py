#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
import importlib.util,json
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
    def test_turnip_callsite_uses_only_sm_profile(self):
        lib=self.root/"usr/lib";lib.mkdir(parents=True)
        icd=self.root/"usr/share/vulkan/icd.d";icd.mkdir(parents=True)
        head=bytearray(64);head[:6]=b"\x7fELF\x02\x01";head[18:20]=(183).to_bytes(2,"little")
        for name in ("libvulkan.so.1","libvulkan_freedreno.so"):(lib/name).write_bytes(head)
        p=icd/"freedreno_icd.cortex-a53.json"
        p.write_text(json.dumps({"ICD":{"library_path":"libvulkan_freedreno.so","api_version":"1.4.0"}}))
        source=Path(__file__).resolve().parents[2]
        self.assertEqual(a.verify_turnip(self.root,source)["icd"]["path"],"usr/share/vulkan/icd.d/"+p.name)
        for name in ("freedreno_icd.cortex-a73.json","freedreno_icd.aarch64.json","freedreno_icd.json"):
            other=icd/name;p.rename(other);p=other
            with self.assertRaises(ValueError):a.verify_turnip(self.root,source)
if __name__=="__main__":unittest.main()

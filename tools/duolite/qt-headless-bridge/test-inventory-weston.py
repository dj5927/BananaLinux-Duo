# SPDX-License-Identifier: MIT
import importlib.util
from pathlib import Path
import tempfile
import unittest

spec=importlib.util.spec_from_file_location("weston_inventory",Path(__file__).with_name("inventory-weston.py"))
M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)


class Projection(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        b=Path(self.tmp.name);self.target=b/"target";self.ref=b/"reference"
        for root in (self.target,self.ref):
            root.mkdir()
            (root/"usr/lib").mkdir(parents=True)
            (root/"lib").mkdir();(root/"lib/ld-linux-aarch64.so.1").write_bytes(b"loader")
        for rel in M.ROOTS:
            f=self.target/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b"fixture")
        for root in (self.target,self.ref):
            (root/"usr/lib/libexisting.so.1.0").write_bytes(b"provider")
            (root/"usr/lib/libexisting.so.1").symlink_to("libexisting.so.1.0")
        (self.target/"usr/lib/libnew.so.1.0").write_bytes(b"provider")
        (self.target/"usr/lib/libnew.so.1").symlink_to("libnew.so.1.0")
        self.orig_elf=M.elf;self.orig_exports=M.B.exported
        def fake_elf(path,executable=False):
            if path.name=="weston":
                return {"soname":[],"needed":["libexisting.so.1","libnew.so.1"],"rpaths":[],"interpreter":"/lib/ld-linux-aarch64.so.1"}
            soname=[]
            if path.name.startswith("libexisting"):soname=["libexisting.so.1"]
            if path.name.startswith("libnew"):soname=["libnew.so.1"]
            return {"soname":soname,"needed":[],"rpaths":[]}
        M.elf=fake_elf;M.B.exported=lambda path:{"symbol@@V1":("FUNC","GLOBAL","DEFAULT",None)}

    def tearDown(self):
        M.elf=self.orig_elf;M.B.exported=self.orig_exports;self.tmp.cleanup()

    def test_preserve_existing_and_only_add_new_alias(self):
        j=M.scan(self.target,self.ref)
        self.assertEqual(j["errors"],[])
        self.assertEqual(j["providers"]["libexisting.so.1"]["action"],"preserve-existing")
        self.assertNotIn("usr/lib/libexisting.so.1.0",j["files"])
        self.assertIn("usr/lib/libnew.so.1.0",j["files"])
        self.assertIn("usr/lib/libnew.so.1",j["files"])
        self.assertFalse(j["projection_approved"])

    def test_existing_abi_drift_refused(self):
        M.B.exported=lambda path:{} if path.is_relative_to(self.ref) else {"old@@V1":("FUNC","GLOBAL","DEFAULT",None)}
        j=M.scan(self.target,self.ref)
        self.assertIn("preserved existing provider ABI delta libexisting.so.1",j["errors"])

    def test_drm_backend_refused(self):
        (self.target/"usr/lib/libweston-14/drm-backend.so").write_bytes(b"foreign")
        with self.assertRaises(ValueError):M.scan(self.target,self.ref)

    def test_no_reference_not_admission(self):
        j=M.scan(self.target)
        self.assertEqual(j["providers"]["libexisting.so.1"]["action"],"candidate-unreviewed")
        self.assertFalse(j["projection_approved"])

if __name__=="__main__":unittest.main()


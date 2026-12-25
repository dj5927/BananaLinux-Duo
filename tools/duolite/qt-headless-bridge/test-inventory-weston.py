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
            rel=path.relative_to(self.target).as_posix() if path.is_relative_to(self.target) else path.relative_to(self.ref).as_posix()
            tags=M.STOCK_RPATHS.get(rel,[])
            if path.name=="weston":
                return {"soname":[],"needed":["libexisting.so.1","libnew.so.1"],"rpaths":[v for _,v in tags],"rpath_tags":tags,"interpreter":"/lib/ld-linux-aarch64.so.1"}
            soname=[]
            if path.name.startswith("libexisting"):soname=["libexisting.so.1"]
            if path.name.startswith("libnew"):soname=["libnew.so.1"]
            return {"soname":soname,"needed":[],"rpaths":[v for _,v in tags],"rpath_tags":tags}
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

    def test_exact_stock_private_provider_alias_and_no_generic_alias(self):
        actual=self.target/M.PRIVATE_VERSIONED
        actual.write_bytes(b"fixed private")
        (self.target/M.PRIVATE_ALIAS).symlink_to(actual.name)
        self.assertEqual(M.exact_private_provider(self.target),actual)
        orig=M.elf
        def fake(path,executable=False):
            result=orig(path,executable)
            if path.name=="weston":result["needed"].append(M.PRIVATE_NAME)
            if path==actual:result["soname"]=[M.PRIVATE_NAME]
            return result
        M.elf=fake
        j=M.scan(self.target,self.ref)
        self.assertIn(M.PRIVATE_ALIAS,j["files"])
        self.assertIn(M.PRIVATE_VERSIONED,j["files"])
        self.assertNotIn("usr/lib/weston/libexec_weston.so",j["files"])
        (self.target/"usr/lib"/M.PRIVATE_NAME).symlink_to("weston/"+actual.name)
        with self.assertRaises(ValueError):M.scan(self.target,self.ref)

    def test_nonstock_or_wrong_kind_rpath_refused(self):
        orig=M.elf
        for tags in ([["RUNPATH","/usr/lib/weston"]],[["RPATH","/tmp/build"]],[]):
            def fake(path,executable=False):
                result=orig(path,executable)
                if path.name=="weston":
                    result["rpath_tags"]=tags;result["rpaths"]=[v for _,v in tags]
                return result
            M.elf=fake
            with self.assertRaises(ValueError):M.scan(self.target,self.ref)

    def test_raw_preserved_rpath_recorded_but_new_projected_rpath_blocked(self):
        orig=M.elf
        def fake(path,executable=False):
            result=orig(path,executable)
            if path.is_relative_to(self.target) and path.name.startswith(("libexisting","libnew")):
                result["rpath_tags"]=[["RPATH","/home/build/sysroot/usr/lib"]]
                result["rpaths"]=["/home/build/sysroot/usr/lib"]
            return result
        M.elf=fake
        j=M.scan(self.target,self.ref)
        self.assertEqual(j["errors"],["unadmitted raw selected provider RPATH/RUNPATH usr/lib/libnew.so.1.0"])
        self.assertEqual(j["providers"]["libexisting.so.1"]["actual_rpath_tags"],[["RPATH","/home/build/sysroot/usr/lib"]])
        self.assertEqual(j["providers"]["libexisting.so.1"]["reference_rpath_tags"],[])
        self.assertNotIn("usr/lib/libexisting.so.1.0",j["files"])

if __name__=="__main__":unittest.main()


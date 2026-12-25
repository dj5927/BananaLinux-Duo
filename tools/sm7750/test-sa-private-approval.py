#!/usr/bin/env python3
import json,os,runpy,tempfile,unittest
from pathlib import Path
g=runpy.run_path(str(Path(__file__).resolve().parent/"sa-source-gate.py"))
class PrivateApprovalTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);self.p=self.root/"local.json"
        self.p.write_text(json.dumps({"fixture":True}));self.p.chmod(0o400)
    def tearDown(self):self.temp.cleanup()
    def test_exact_owner_readonly(self):self.assertEqual(g["private_obj"](self.p),{"fixture":True})
    def test_writable_denied(self):
        self.p.chmod(0o600)
        with self.assertRaises(ValueError):g["private_obj"](self.p)
    def test_symlink_denied(self):
        q=self.root/"foreign";q.symlink_to(self.p)
        with self.assertRaises(ValueError):g["private_obj"](q)
    def test_multiple_links_denied(self):
        q=self.root/"link";os.link(self.p,q)
        with self.assertRaises(ValueError):g["private_obj"](self.p)
    def test_foreign_parent_symlink_denied(self):
        real=self.root/"real";real.mkdir();link=self.root/"linked";link.symlink_to(real,target_is_directory=True)
        p=real/"local.json";p.write_text("{}");p.chmod(0o400)
        with self.assertRaises(ValueError):g["private_obj"](link/"local.json")
    def test_tracked_hard_null(self):
        self.assertEqual(g["obj"](Path(__file__).resolve().parents[2]/g["LOCK"]),g["TRACKED_NULL"])
if __name__=="__main__":unittest.main()

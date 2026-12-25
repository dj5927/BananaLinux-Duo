#!/usr/bin/env python3
"""One-launch proof guards, real root-owned temp files but no runtime."""
import importlib.util,json,os,tempfile,unittest
from unittest import mock
from pathlib import Path
P=Path(__file__).resolve().parents[2]/"system/rootfs/usr/libexec/banana/bf-owner-test.py"
spec=importlib.util.spec_from_file_location("bf",P)
M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
class Proof(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.dir=Path(self.tmp.name)/"proof";self.dir.mkdir(mode=0o700)
        self.path=self.dir/"verified.json"
        self.record={"format":"fixture","launch":M.launch_process(os.getpid()),"core":"actual core identity","snapshot":{"bytes":1}}
    def tearDown(self):self.tmp.cleanup()
    def local(self):return mock.patch.object(M,"proof_path",side_effect=lambda p:p)
    def test_real_single_consumption(self):
        with self.local():
            M.write_proof(self.path,self.record)
            M.consume_proof(self.path,self.record)
            self.assertFalse(self.dir.exists())
            with self.assertRaises(OSError):M.consume_proof(self.path,self.record)
    def test_wrong_session(self):
        with self.local():
            M.write_proof(self.path,self.record)
            wrong=dict(self.record);wrong["core"]="different"
            with self.assertRaises(ValueError):M.consume_proof(self.path,wrong)
    def test_alias(self):
        with self.local():
            M.write_proof(self.path,self.record)
            os.link(self.path,self.dir/"alias")
            with self.assertRaises(ValueError):M.consume_proof(self.path,self.record)
    def test_tamper(self):
        with self.local():
            M.write_proof(self.path,self.record)
            self.path.write_text('{"format":"other"}')
            with self.assertRaises(ValueError):M.consume_proof(self.path,self.record)
    def test_invalid_ancestry_and_path(self):
        with self.assertRaises(ValueError):M.launch_process(1)
        with self.assertRaises(ValueError):M.launch_process(2147483647)
        with self.assertRaises(ValueError):M.proof_path(Path('/data/banana/fake.json'))
        with self.assertRaises(ValueError):M.proof_path(self.path)
    def test_writable_root_rejected(self):
        with self.assertRaises(ValueError):M.immutable_snapshot(self.dir,"fbneo","/usr/lib/libretro/fbneo_libretro.so")
    def test_full_hash_before_geometry(self):
        run=P.with_name("run-retroarch").read_text()
        self.assertLess(run.index("! duo_bf_private_probe"),run.index("/usr/bin/bananafront --duo-display-probe",run.index("! duo_bf_private_probe")))
        self.assertIn("verify_marker(root,a.system,a.core,verify_payload=True)",P.read_text())
        self.assertIn("consume_proof(a.receipt",P.read_text())
if __name__=="__main__":unittest.main()

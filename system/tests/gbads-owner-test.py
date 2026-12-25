#!/usr/bin/env python3
"""Isolated fixture tests, no actual ROM/header, existing save, firmware or device."""
import importlib.util, os, tempfile, unittest
from pathlib import Path
root=Path(__file__).resolve().parents[2]
helper=root/"buildroot/board/duolite/owner-test/gbads-native-owner-test.py"
spec=importlib.util.spec_from_file_location("gbads_owner",helper)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Test(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.d=Path(self.tmp.name);self.s=self.d/"roms/gba";self.s.mkdir(parents=True)
        self.r=self.s/"Test.gba";self.r.write_bytes(b"synthetic fixture")
        self.old=self.d/"saves/gba/Test.srm";self.old.parent.mkdir(parents=True)
        self.old.write_bytes(b"X"*512)
        self.store=self.d/m.ROOT_REL;self.p=self.store/"saves/Test.srm"
    def tearDown(self): self.tmp.cleanup()
    def check(self,create=True): return m.admit(self.d,self.r,self.p,create)
    def test_isolation(self):
        self.assertEqual(self.check(),self.p)
        self.assertFalse(self.p.exists())
        self.p.write_bytes(b"Y"*8192);self.assertEqual(self.check(False),self.p)
        self.assertEqual(self.old.read_bytes(),b"X"*512)
    def test_reject_canonical(self):
        with self.assertRaises(ValueError):m.admit(self.d,self.r,self.old,True)
        self.assertFalse(self.store.exists())
    def test_duplicate(self):
        (self.s/"test.zip").write_bytes(b"synthetic")
        with self.assertRaises(ValueError):self.check()
    def test_rom_symlink(self):
        self.r.unlink();self.r.symlink_to(self.old)
        with self.assertRaises(ValueError):self.check()
    def test_state_symlink(self):
        self.check();(self.store/"states/escape").symlink_to(self.old)
        with self.assertRaises(ValueError):self.check()
    def test_alias(self):
        self.check();os.link(self.old,self.p)
        with self.assertRaises(ValueError):self.check()
    def test_recovery(self):
        self.check();(self.store/"saves/.gbads-recovery.raw").write_bytes(b"recover")
        with self.assertRaises(ValueError):self.check()
    def test_raw_size(self):
        self.check();self.p.write_bytes(b"bad")
        with self.assertRaises(ValueError):self.check()
    def test_guard_host(self):
        with self.assertRaises((OSError,ValueError)):m.gate()
if __name__=="__main__":unittest.main()

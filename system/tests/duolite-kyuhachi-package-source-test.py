#!/usr/bin/env python3
"""Dormant source-only contract; does not launch a native emulator."""
from pathlib import Path
import importlib.util
import tempfile
import subprocess
import os
import unittest

LIB=Path(__file__).resolve().parents[1]/"rootfs/usr/libexec/banana"
spec=importlib.util.spec_from_file_location("paths",LIB/"kyuhachi-lite-paths.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class Contract(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
        self.d=Path(self.t.name)
        self.rom=self.d/"roms/pc98/fixture.hdi";self.rom.parent.mkdir(parents=True);self.rom.write_bytes(b"fixture")
    def test_canonical_separation(self):
        uid,state,save=m.prepare(self.d,self.rom)
        self.assertEqual(Path(state),self.d/"states/pc98/kyuhachi"/uid)
        self.assertEqual(Path(save),self.d/"saves")
        self.assertFalse((self.d/"saves/pc98/kairo98").exists())
    def test_native_legacy_disk_refused(self):
        uid,state,_=m.prepare(self.d,self.rom)
        legacy=Path(state)/"profile/disk";legacy.mkdir(parents=True)
        p=legacy/"disk.hdi";p.write_bytes(b"old")
        with self.assertRaisesRegex(ValueError,"old working disk"):m.prepare(self.d,self.rom)
        self.assertEqual(p.read_bytes(),b"old")
        p.unlink()
        old=self.d/"banana/kyuhachix/games"/uid/"saves";old.mkdir(parents=True)
        p=old/"old.g98s";p.write_bytes(b"state")
        with self.assertRaisesRegex(ValueError,"old Kyuhachi save"):m.prepare(self.d,self.rom)
        self.assertEqual(p.read_bytes(),b"state")
    def test_unsafe_source_and_dormant_route(self):
        link=self.rom.with_name("link.hdi");link.symlink_to(self.rom)
        with self.assertRaises(ValueError):m.prepare(self.d,link)
        marker=self.d/"board";marker.write_text("duolite\n")
        runner=self.d/"run";runner.write_text((LIB/"run-kyuhachi").read_text().replace("/etc/banana/board",str(marker)));runner.chmod(0o755)
        result=subprocess.run([runner,self.rom],env={**os.environ,"BANANA_KYUHACHI_DATA":str(self.d)},capture_output=True)
        self.assertEqual(result.returncode,69)
        self.assertFalse((self.d/"banana").exists())

if __name__=="__main__":unittest.main()

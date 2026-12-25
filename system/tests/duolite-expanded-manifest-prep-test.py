#!/usr/bin/env python3
"""Manifest-only local staging fixtures. Never an approval or image."""
import hashlib,io,runpy,stat,tarfile,tempfile,unittest
from pathlib import Path
P=Path(__file__).resolve().parents[2]/"tools/duolite/prepare-expanded-owner-manifests.py"
M=runpy.run_path(str(P))
def sha(x):return hashlib.sha256(x).hexdigest()
class Prep(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name).resolve()
    def tearDown(self):self.tmp.cleanup()
    def tar(self,rows):
        p=self.root/"source.tar"
        with tarfile.open(p,"w") as t:
            for rel,mode,raw in rows:
                m=tarfile.TarInfo(rel);m.size=len(raw);m.mode=mode;t.addfile(m,io.BytesIO(raw))
        return p
    def test_exact_archive(self):
        raw=b"#!/bin/sh\n"
        with tarfile.open(self.tar([("system/rootfs/s",0o755,raw)])) as t:
            self.assertEqual(M["archive_bytes"](t,"system/rootfs/s",sha(raw),len(raw),0o755),raw)
            with self.assertRaises(ValueError):M["archive_bytes"](t,"system/rootfs/s",sha(raw),len(raw),0o644)
            with self.assertRaises(ValueError):M["archive_bytes"](t,"system/rootfs/s","a"*64,len(raw),0o755)
    def test_duplicate_archive(self):
        with tarfile.open(self.tar([("same",0o644,b"a"),("same",0o644,b"a")])) as t:
            with self.assertRaises(ValueError):M["archive_bytes"](t,"same",sha(b"a"),1,0o644)
    def test_copy_regular_exact(self):
        p=self.root/"src";p.write_bytes(b"exact");p.chmod(0o644)
        out=self.root/"out";out.mkdir()
        row=M["X"]["file_info"](p)
        M["stage_file"](out,"usr/share/file",p,row)
        self.assertEqual(M["X"]["file_info"](out/"usr/share/file"),row)
        with self.assertRaises(ValueError):M["stage_file"](out,"usr/share/file",p,row)
        p.write_bytes(b"changed")
        with self.assertRaises(ValueError):M["stage_file"](out,"usr/share/another",p,row)
    def test_copy_relative_alias(self):
        src=self.root/"src";src.symlink_to("libQt6Core.so.6.12.1")
        out=self.root/"out";out.mkdir()
        row={"kind":"symlink","mode":0o777,"target":"libQt6Core.so.6.12.1"}
        M["stage_file"](out,"usr/lib/libQt6Core.so.6",src,row)
        self.assertEqual((out/"usr/lib/libQt6Core.so.6").readlink().as_posix(),row["target"])
        row["target"]="../../../secret"
        bad=self.root/"bad";bad.symlink_to(row["target"])
        with self.assertRaises(ValueError):M["stage_file"](out,"usr/lib/escape",bad,row)
    def test_hardlink_input_refused(self):
        import os
        p=self.root/"src";p.write_bytes(b"x");p.chmod(0o644)
        os.link(p,self.root/"alias")
        out=self.root/"out";out.mkdir()
        with self.assertRaises(ValueError):M["stage_file"](out,"usr/share/file",p,M["X"]["file_info"](p))
if __name__=="__main__":unittest.main()

#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read-only exact existing archive test; writes only isolated temp fixtures."""
import hashlib,os,runpy,sys,tarfile,tempfile,unittest
from pathlib import Path
g=runpy.run_path(str(Path(__file__).with_name("fix-sm7750-vendored-zlib-cmake.py")))
path=Path(sys.argv.pop(1)).resolve(strict=True)
assert hashlib.file_digest(path.open("rb"),"sha256").hexdigest()=="32d73531d0fe743cfb27c0e11fb4869d495f6fd6a0162353fb73e29c26af64a7"
with tarfile.open(path,"r:gz") as t:
    members=[m for m in t.getmembers() if m.name.endswith("/"+g["REL"].as_posix())]
    assert len(members)==1 and members[0].isfile()
    raw=t.extractfile(members[0]).read()
class ExactSource(unittest.TestCase):
    def test_one_line_delta(self):
        a=g["rewrite"](raw)
        self.assertEqual(a.splitlines()[1:],raw.splitlines()[1:])
        self.assertEqual(hashlib.sha256(a).hexdigest(),g["AFTER"])
    def test_unknown_input(self):
        with self.assertRaises(ValueError):g["rewrite"](raw+b"\n")
    def test_already_modified(self):
        with self.assertRaises(ValueError):g["rewrite"](g["rewrite"](raw))
    def stage(self,base):
        p=base/g["REL"];p.parent.mkdir(parents=True);p.write_bytes(raw);return p
    def test_patch_fixture(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.stage(Path(d));p.chmod(0o640);g["patch"](Path(d))
            self.assertEqual(p.read_bytes(),g["rewrite"](raw))
            self.assertEqual(p.stat().st_mode&0o777,0o640)
    def test_old_atime_not_a_content_change(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);p=self.stage(base);m=p.stat().st_mtime_ns
            os.utime(p,ns=(1,m));g["patch"](base)
            self.assertEqual(p.read_bytes(),g["rewrite"](raw))
    def test_symlink_refused(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);p=self.stage(base);q=p.with_name("real")
            p.rename(q);p.symlink_to(q)
            with self.assertRaises(ValueError):g["patch"](base)
            self.assertEqual(q.read_bytes(),raw)
    def test_hardlink_refused(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);p=self.stage(base);q=p.with_name("second")
            os.link(p,q)
            with self.assertRaises(ValueError):g["patch"](base)
            self.assertEqual(q.read_bytes(),raw)
unittest.main()

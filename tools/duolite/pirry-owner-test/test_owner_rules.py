#!/usr/bin/env python3
"""Host-only fixture: no game, BIOS, graphics, network or runtime launch."""
import importlib.util,os,stat,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m=load("pirry_owner",HERE/"pirry-owner-test-supervisor.py")
prep=load("pirry_prep",HERE/"prepare.py")
class OwnerRules(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.data=Path(self.tmp.name).resolve()
    def tearDown(self):self.tmp.cleanup()
    def test_fresh_namespace_and_lock(self):
        root,lock=m.test_data_root(self.data)
        try:
            self.assertEqual(root,self.data/"banana/owner-sa-test/pirry")
            self.assertEqual(stat.S_IMODE(root.stat().st_mode),0o700)
            with self.assertRaises(BlockingIOError):m.test_data_root(self.data)
            m.check_test_storage(root)
        finally:os.close(lock)
    def test_no_link_namespace(self):
        other=self.data/"elsewhere";other.mkdir()
        (self.data/"banana").symlink_to(other)
        with self.assertRaises(OSError):m.test_data_root(self.data)
        self.assertEqual(list(other.iterdir()),[])
    def test_no_hardlink_backup(self):
        root,lock=m.test_data_root(self.data)
        try:
            (root/"saves/saturn").mkdir(parents=True)
            old=self.data/"canonical";old.write_bytes(b"untouched")
            os.link(old,root/"saves/saturn/backup.bin")
            with self.assertRaises(ValueError):m.check_test_storage(root)
            self.assertEqual(old.read_bytes(),b"untouched")
        finally:os.close(lock)
    def test_no_link_state_ancestor(self):
        root,lock=m.test_data_root(self.data)
        try:
            old=self.data/"canonical";old.mkdir()
            (root/"states").symlink_to(old)
            with self.assertRaises(ValueError):m.check_test_storage(root)
            self.assertEqual(list(old.iterdir()),[])
        finally:os.close(lock)
    def test_immutable_fixture_rejected(self):
        f=self.data/"marker";f.write_bytes(b"owner")
        with self.assertRaises((ValueError,OSError)):m.immutable_file(f)
        q=self.data/"alias";q.symlink_to(f)
        with self.assertRaises(OSError):m.immutable_file(q)
    def test_missing_parent_session_before_storage(self):
        from unittest.mock import patch
        with patch.dict(os.environ,{},clear=True):
            with self.assertRaisesRegex(ValueError,"private parent session"):m.run(self.data/"not-a-game.chd")
        self.assertEqual(list(self.data.iterdir()),[])
    def test_exact_transform_fail_closed(self):
        with self.assertRaises(ValueError):prep.once("one one","one","two")
        with self.assertRaises(ValueError):prep.once("absent","one","two")
        self.assertEqual(prep.once("one","one","two"),"two")
        with self.assertRaises((ValueError,OSError)):prep.prepare(self.data)
        self.assertEqual(list(self.data.iterdir()),[])
if __name__=="__main__":unittest.main()

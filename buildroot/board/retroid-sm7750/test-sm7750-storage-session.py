#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
import importlib.util
import pathlib
import tempfile
import unittest
p=pathlib.Path(__file__).with_name("sm7750-storage-session.py")
s=importlib.util.spec_from_file_location("storage",p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def fixture(mode):
    data="0:42 / /data rw,nodev,nosuid,noexec - tmpfs tmpfs rw" if mode=="volatile" else "179:4 / /data rw,nodev,nosuid,noexec - exfat /dev/test rw"
    return "1 0 179:3 / / ro - squashfs /dev/root ro\n2 1 "+data+"\n3 1 0:43 / /run rw - tmpfs tmpfs rw\n4 1 0:44 / /tmp rw - tmpfs tmpfs rw\n"
class Test(unittest.TestCase):
    def test_volatile(self):m.mount_contract(m.mountinfo(fixture("volatile")),"volatile")
    def test_persistent(self):m.mount_contract(m.mountinfo(fixture("persistent")),"persistent")
    def test_wrong_mode(self):
        with self.assertRaises(ValueError):m.mount_contract(m.mountinfo(fixture("volatile")),"persistent")
    def test_internal_or_wrong_fs(self):
        with self.assertRaises(ValueError):m.mount_contract(m.mountinfo(fixture("persistent").replace("exfat","ext4")),"persistent")
    def test_missing_security(self):
        with self.assertRaises(ValueError):m.mount_contract(m.mountinfo(fixture("persistent").replace(",noexec","")),"persistent")
    def test_writable_root(self):
        with self.assertRaises(ValueError):m.mount_contract(m.mountinfo(fixture("volatile").replace(" / ro "," / rw ")),"volatile")
    def test_duplicate(self):
        with self.assertRaises(ValueError):m.mountinfo(fixture("volatile")+"5 1 0:39 / /data rw - tmpfs tmpfs rw\n")
    def test_symlink_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            (root/"escape").symlink_to("/tmp")
            with self.assertRaises(OSError):m.ensure_dirs(root,("escape/no",))
    def test_dirs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp);m.ensure_dirs(root,("banana/logs","saves","states"))
            self.assertTrue((root/"banana/logs").is_dir())
if __name__=="__main__":unittest.main()

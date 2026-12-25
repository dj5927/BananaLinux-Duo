# SPDX-License-Identifier: MIT
"""Synthetic target path/dependency tests; never claim actual Qt ELF proof."""
import pathlib
import runpy
import tempfile
import unittest


a = runpy.run_path(str(pathlib.Path(__file__).with_name("audit-target.py")))


class Target(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temp.name).resolve()
        self.lib = self.root / "usr/lib"
        self.lib.mkdir(parents=True)
        self.platforms = self.lib / "qt6/plugins/platforms"
        self.platforms.mkdir(parents=True)
        self.meta = {}
        for m in a["MODULES"]:
            alias = "libQt6" + m + ".so.6"
            path = self.lib / (alias + ".12.1")
            path.write_bytes(m.encode())
            (self.lib / alias).symlink_to(path.name)
            self.meta[path] = (["libsupport.so.1"], alias)
        dep = self.lib / "libsupport.so.1"
        dep.write_bytes(b"support")
        self.meta[dep] = ([], "libsupport.so.1")
        self.qpa = self.platforms / "libqwayland.so"
        self.qpa.write_bytes(b"fake wayland plugin")
        self.meta[self.qpa] = (["libQt6WaylandClient.so.6", "libQt6Gui.so.6"], None)

    def tearDown(self): self.temp.cleanup()

    def check(self):
        return a["audit"](self.root, inspect=self.meta.__getitem__, check_xkb=False)

    def test_static_shape_never_admits_runtime(self):
        r = self.check()
        self.assertTrue(r["static_closure_passed"])
        self.assertFalse(r["runtime_admitted"])
        self.assertFalse(r["physical_tested"])

    def test_missing_dependency(self):
        (self.lib / "libsupport.so.1").unlink()
        with self.assertRaises(ValueError): self.check()

    def test_wrong_version_or_soname(self):
        name = self.lib / "libQt6Core.so.6"
        name.unlink()
        path = self.lib / "libQt6Core.so.6.11.0"
        path.write_bytes(b"wrong")
        name.symlink_to(path.name)
        with self.assertRaises(ValueError): self.check()

    def test_wrong_backend(self):
        (self.platforms / "libqeglfs.so").write_bytes(b"foreign")
        with self.assertRaises(ValueError): self.check()

    def test_other_qpa_refused_final_but_exactly_recognized_raw(self):
        for name in ("libqvnc.so", "libqvkkhrdisplay.so", "libqoffscreen.so", "libqminimal.so"):
            (self.platforms/name).write_bytes(name.encode())
        with self.assertRaises(ValueError): self.check()
        excluded={}
        plugins,qpa=a["discover_plugins"](self.root,excluded_platforms=excluded)
        self.assertEqual(plugins,{self.qpa})
        self.assertEqual(qpa,self.qpa)
        self.assertEqual(len(excluded),4)
        for rel,row in excluded.items():
            self.assertEqual(row["sha256"],a["file_digest"](self.root/rel))
            self.assertEqual(row["reason"],"private-fixed-wayland-only")

    def test_no_host_tools(self):
        tool = self.root / "usr/bin/moc"
        tool.parent.mkdir()
        tool.write_bytes(b"host")
        with self.assertRaises(ValueError): self.check()

    def test_absolute_target_relative_link_and_escape_denied(self):
        # Absolute links inside the filesystem resolve under the target root.
        link = self.lib / "libalias.so.1"
        link.symlink_to("/usr/lib/libsupport.so.1")
        self.assertEqual(a["resolve"](self.root, "usr/lib/libalias.so.1"), self.lib / "libsupport.so.1")
        link.unlink()
        link.symlink_to("../../../../etc/passwd")
        with self.assertRaises(ValueError): a["resolve"](self.root, "usr/lib/libalias.so.1")

    def test_real_elf_inspector_denies_fixture_bytes(self):
        with self.assertRaises(ValueError): a["elf"](self.qpa)


if __name__ == "__main__": unittest.main()

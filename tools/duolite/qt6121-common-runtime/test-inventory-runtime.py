"""Synthetic runtime projection metadata only; no target binaries executed."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

s = spec_from_file_location("inventory", Path(__file__).with_name("inventory-runtime.py"))
I = module_from_spec(s); s.loader.exec_module(I)


class Inventory(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "actual"
        self.prior = Path(self.tmp.name) / "prior"
        self.root.mkdir(); self.prior.mkdir()
        for mod in I.A.MODULES:
            n = "libQt6" + mod + ".so"
            self.fake("usr/lib/" + n + ".6.12.1")
            self.link("usr/lib/" + n + ".6", n + ".6.12.1")
            self.link("usr/lib/" + n, n + ".6")
        self.fake("usr/lib/libc.so.6")
        self.fake("usr/lib/libEGL.so.1.0.0")
        self.link("usr/lib/libEGL.so.1", "libEGL.so.1.0.0")
        self.fake("usr/lib/dri/libdril_dri.so")
        self.link("usr/lib/dri/msm_dri.so", "libdril_dri.so")
        self.fake("usr/lib/qt6/plugins/platforms/libqwayland.so")
        self.put(self.root, "usr/share/X11/xkb/rules/base", b"fixture")
        self.link("usr/share/X11/xkb/rules/evdev", "base")
        self.put(self.root, "usr/share/X11/xkb/symbols/us", b"fixture")
        self.put(self.root, "usr/lib/libQt6Core.a", b"must not include")
        self.put(self.root, "usr/include/qt6/private.h", b"must not include")
        self.put(self.prior, "usr/lib/libEGL.so.1.0.0", b"old distinct provider")

    @staticmethod
    def put(root, rel, data):
        f = root / rel
        f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(data)

    def fake(self, rel):
        self.put(self.root, rel, b"\x7fELFsynthetic-not-an-actual-library")

    def link(self, rel, to):
        f = self.root / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.symlink_to(to)

    @staticmethod
    def info(f):
        if f.name == "libqwayland.so":
            return {"needed": ["libQt6WaylandClient.so.6", "libQt6Gui.so.6"], "soname": [], "rpaths": ["$ORIGIN"]}
        if f.name.startswith("libQt6"):
            return {"needed": ["libc.so.6"], "soname": [f.name.removesuffix(".12.1")], "rpaths": []}
        if f.name == "libEGL.so.1.0.0":
            return {"needed": ["libc.so.6"], "soname": ["libEGL.so.1"], "rpaths": []}
        return {"needed": [], "soname": [f.name], "rpaths": []}

    def test_selected_runtime_prior_roles_and_symlink_chains(self):
        with patch.object(I, "elf_info", self.info):
            d = I.inventory(self.root, self.prior)
        self.assertFalse(d["projection_approved"])
        self.assertFalse(d["physical_qualified"])
        self.assertEqual(d["files"]["usr/lib/libEGL.so.1.0.0"]["change"], "replace-review")
        self.assertTrue(d["files"]["usr/lib/libc.so.6"]["protected_base_provider"])
        self.assertEqual(d["files"]["usr/lib/libc.so.6"]["change"],"missing-protected-provider-review")
        self.assertEqual(d["files"]["usr/lib/libQt6Core.so"]["actual"]["target"], "libQt6Core.so.6")
        self.assertEqual(d["files"]["usr/lib/libQt6Core.so.6"]["actual"]["target"], "libQt6Core.so.6.12.1")
        self.assertEqual(d["files"]["usr/lib/dri/msm_dri.so"]["actual"]["target"], "libdril_dri.so")
        self.assertEqual(d["files"]["usr/share/X11/xkb/rules/evdev"]["actual"]["kind"], "symlink")
        self.assertNotIn("usr/lib/libQt6Core.a", d["files"])
        self.assertNotIn("usr/include/qt6/private.h", d["files"])
        self.assertEqual(d["elf"]["usr/lib/qt6/plugins/platforms/libqwayland.so"]["rpaths"], ["$ORIGIN"])

    def test_target_symlink_never_reads_host(self):
        self.link("usr/lib/dri/escape.so", "/etc/passwd")
        with patch.object(I, "elf_info", self.info), self.assertRaises((OSError, ValueError)):
            I.inventory(self.root, self.prior)

    def test_nonwayland_qpa_excluded_but_required_integration_retained(self):
        unexpected=["usr/lib/qt6/plugins/platforms/"+n for n in ("libqvnc.so","libqvkkhrdisplay.so","libqoffscreen.so","libqminimal.so")]
        required="usr/lib/qt6/plugins/wayland-graphics-integration-client/libqt-plugin-wayland-egl.so"
        for rel in unexpected+[required]: self.fake(rel)
        with patch.object(I,"elf_info",self.info):
            d=I.inventory(self.root,self.prior)
        self.assertEqual(set(d["excluded_qpa_platforms"]),set(unexpected))
        self.assertTrue(set(unexpected).isdisjoint(d["files"]))
        self.assertIn(required,d["files"])
        self.assertIn("usr/lib/qt6/plugins/platforms/libqwayland.so",d["files"])

    def test_prior_symlink_ancestor_refused(self):
        (self.prior / "etc").symlink_to("/etc")
        self.put(self.root, "etc/fonts/fonts.conf", b"fixture")
        with patch.object(I, "elf_info", self.info), self.assertRaises((OSError, ValueError)):
            I.inventory(self.root, self.prior)


if __name__ == "__main__":
    unittest.main()

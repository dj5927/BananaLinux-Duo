# SPDX-License-Identifier: MIT
import pathlib
import runpy
import unittest


p = runpy.run_path(str(pathlib.Path(__file__).with_name("profile.py")))


def base(model):
    return "\n".join([*(k + "=y" for k in ("BR2_aarch64", "BR2_DOWNLOAD_FORCE_CHECK_HASHES", *p["BOARD"][model])),
                      "# BR2_PACKAGE_QT6 is not set", "BR2_PACKAGE_BANANA_ARMSX2=y", "BR2_PACKAGE_LIBRETRO_GPSP=y", ""])


class Profile(unittest.TestCase):
    def test_both_models_keep_old_sa_and_deny_runtime_claim(self):
        for model in p["BOARD"]:
            b = base(model)
            r = p["generate"](b, model)
            result = p["verify"](b, r, model)
            self.assertTrue(result["required_symbols_resolved"])
            self.assertFalse(result["runtime_admitted"])
            self.assertFalse(result["source_graph_reviewed"])
            self.assertIn("BR2_PACKAGE_BANANA_ARMSX2=y", r)

    def test_wrong_board_and_qt_baseline(self):
        for b in (base("sm7750"), base("lite").replace("# BR2_PACKAGE_QT6 is not set", "BR2_PACKAGE_QT6=y")):
            with self.assertRaises(ValueError): p["generate"](b, "lite")

    def test_missing_module_backend_and_existing_package(self):
        b = base("lite")
        c = p["generate"](b, "lite")
        for old, new in (("BR2_PACKAGE_QT6BASE_GUI=y", "# BR2_PACKAGE_QT6BASE_GUI is not set"),
                         ("# BR2_PACKAGE_WESTON is not set", "BR2_PACKAGE_WESTON=y"),
                         ("# BR2_PACKAGE_QT6BASE_LINUXFB is not set", "BR2_PACKAGE_QT6BASE_LINUXFB=y"),
                         ("BR2_PACKAGE_BANANA_ARMSX2=y", "# BR2_PACKAGE_BANANA_ARMSX2 is not set"),
                         ('BR2_PACKAGE_QT6BASE_DEFAULT_QPA="wayland"', 'BR2_PACKAGE_QT6BASE_DEFAULT_QPA="eglfs"')):
            with self.subTest(old=old), self.assertRaises(ValueError): p["verify"](b, c.replace(old, new), "lite")

    def test_duplicate_symbol_refused(self):
        with self.assertRaises(ValueError): p["generate"](base("lite") + "BR2_aarch64=y\n", "lite")


if __name__ == "__main__": unittest.main()

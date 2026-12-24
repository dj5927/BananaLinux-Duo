#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check that real package hooks stage, rather than fake, portable notices."""
import pathlib
import shutil
import subprocess
import tempfile
import unittest

BASE = pathlib.Path(__file__).resolve().parents[2]


class PortableNotices(unittest.TestCase):
    def test_exact_recipe_hooks_in_every_duo_family_profile(self):
        for short, core in (("ngp", "mednafen_ngp"), ("wswan", "mednafen_wswan")):
            # These source packages and their notice digests are independently
            # pinned and audited; this fixture exercises the actual install hook.
            package = f"libretro-beetle-{short}"
            recipe = BASE / "buildroot/package" / package / f"{package}.mk"
            key = package.upper().replace("-", "_")
            for config, wanted in (
                ({"BR2_BANANA_DUOLITE": "y", "BR2_BANANA_DUO_FAMILY": "y"}, True),
                ({"BR2_BANANA_SM7750_BETA3_CANDIDATE": "y",
                  "BR2_BANANA_DUO_FAMILY": "y"}, True),
                ({"BR2_BANANA_DUO_FAMILY": "n"}, False),
            ):
                with self.subTest(package=package, config=config):
                    with tempfile.TemporaryDirectory() as d:
                        root = pathlib.Path(d)
                        (root / "src").mkdir()
                        license_bytes = b"unchanged upstream COPYING fixture\n"
                        (root / "src/COPYING").write_bytes(license_bytes)
                        shutil.copyfile(recipe, root / "package.mk")
                        makefile = (
                            "include package.mk\n"
                            "TARGET_DIR := target\n"
                            "INSTALL := install\n"
                            ".PHONY: src/stamp\n"
                            f"src/stamp:\n\t$(foreach hook,$({key}_POST_INSTALL_TARGET_HOOKS),$($(hook)))\n"
                        )
                        subprocess.run(
                            ["make", "-s", "-f", "-", "src/stamp",
                             *(f"{k}={v}" for k, v in config.items())],
                            input=makefile, text=True, cwd=root, check=True,
                        )
                        got = root / "target/usr/share/licenses/duolite-portable" / core / "COPYING"
                        self.assertEqual(got.is_file(), wanted)
                        if wanted:
                            self.assertEqual(got.read_bytes(), license_bytes)


if __name__ == "__main__":
    unittest.main()

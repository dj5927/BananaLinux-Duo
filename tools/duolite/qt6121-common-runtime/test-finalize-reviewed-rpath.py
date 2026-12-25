# SPDX-License-Identifier: MIT
"""Host-only synthetic ELF fixtures, never modify or execute target artifacts."""
from pathlib import Path
import os
import runpy
import shutil
import subprocess
import tempfile
import unittest

M=runpy.run_path(str(Path(__file__).with_name("finalize-reviewed-rpath.py")))


class Finalization(unittest.TestCase):
    def test_only_confined_origin_or_exact_build_paths(self):
        b=Path("/home/example/own-build")
        M["allowed_paths"]("usr/lib/libQt6Core.so.6.12.1",["$ORIGIN"],b)
        M["allowed_paths"]("usr/lib/qt6/plugins/platforms/libqwayland.so",["$ORIGIN/../../../"],b)
        M["allowed_paths"]("usr/lib/libfoo.so.1",["/home/example/own-build/host/sysroot/usr/lib:/home/example/own-build/build/foo/.libs"],b)
        for raw in ("$ORIGIN/../../../../","/usr/lib","/home/example/foreign/host","/home/example/own-build/../foreign","$ORIGIN:"):
            with self.subTest(raw=raw),self.assertRaises(ValueError):
                M["allowed_paths"]("usr/lib/qt6/plugins/platforms/libqwayland.so",[raw],b)

    def test_real_native_synthetic_rpath_removal_strict_binary_contract(self):
        tool=os.environ.get("QT_FINALIZER_HOST_FIXTURE_PATCHELF")
        if not tool:self.skipTest("explicit real native host fixture patchelf unavailable")
        with tempfile.TemporaryDirectory() as tmp:
            r=Path(tmp);source=r/"fixture.c";raw=r/"libfixture.so";after=r/"after.so"
            source.write_text("int private_fixture_symbol(void) { return 23; }\n")
            subprocess.run(["/usr/bin/cc","-shared","-fPIC","-Wl,-soname,libfixture.so.1",
                            "-Wl,-rpath,$ORIGIN/fixture-only",str(source),"-o",str(raw)],check=True)
            shutil.copyfile(raw,after)
            subprocess.run([tool,"--remove-rpath",str(after)],check=True)
            before=raw.read_bytes();changed=after.read_bytes()
            M["immutable_difference"](before,changed,["$ORIGIN/fixture-only"])
            self.assertEqual(M["contract"](raw),M["contract"](after))
            again=r/"again.so";shutil.copyfile(raw,again)
            subprocess.run([tool,"--remove-rpath",str(again)],check=True)
            self.assertEqual(again.read_bytes(),changed)
            altered=bytearray(changed);altered[4]^=1
            with self.assertRaises(ValueError):
                M["immutable_difference"](before,altered,["$ORIGIN/fixture-only"])
            with self.assertRaises(ValueError):
                M["immutable_difference"](before,changed,["some other path"])


if __name__=="__main__":unittest.main()

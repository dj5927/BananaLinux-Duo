# SPDX-License-Identifier: MIT
import runpy
from pathlib import Path
import tempfile
import unittest

M=runpy.run_path(str(Path(__file__).with_name("build-bridge-artifacts.py")))


class ArtifactGuard(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        (self.root/"usr/include").mkdir(parents=True);(self.root/"usr/lib").mkdir()
        self.sdk={"pc":Path("/fake/target/pkg-config"),"env":{},"sysroot":self.root}
        self.globals=M["pkg"].__globals__;self.original=self.globals["run"]

    def tearDown(self):
        self.globals["run"]=self.original;self.tmp.cleanup()

    def test_only_target_sdk_flags(self):
        self.globals["run"]=lambda cmd,env: "6.12.1\n" if "--modversion" in cmd else "-I"+str(self.root/"usr/include")+" -L"+str(self.root/"usr/lib")+" -lQt6Widgets"
        versions,args=M["pkg"](self.sdk,("Qt6Widgets",))
        self.assertEqual(versions,{"Qt6Widgets":"6.12.1"});self.assertIn("-lQt6Widgets",args)

    def test_host_or_rpath_rejected(self):
        for text in ("-I/usr/include -lQt6Widgets","-Wl,-rpath,/tmp -lQt6Widgets"):
            self.globals["run"]=lambda cmd,env:"6.12.1\n" if "--modversion" in cmd else text
            with self.assertRaises(ValueError):M["pkg"](self.sdk,("Qt6Widgets",))

    def test_incomplete_actual_target_refused(self):
        p=self.root/"lite";p.mkdir()
        with self.assertRaises(FileNotFoundError):M["build_evidence"](p,"lite","weston","0"*64)

    def test_wrong_model_refused(self):
        p=self.root/"lite";p.mkdir()
        with self.assertRaises(ValueError):M["build_evidence"](p,"sm7750","weston","0"*64)

if __name__=="__main__":unittest.main()


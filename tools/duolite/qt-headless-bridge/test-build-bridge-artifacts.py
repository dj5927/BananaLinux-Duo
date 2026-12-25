# SPDX-License-Identifier: MIT
import runpy
import hashlib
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

    def test_exact_named_sdk_without_staging_alias(self):
        build=self.root/"build";host=build/"host"
        (host/"bin").mkdir(parents=True);ext=host/"opt/ext-toolchain/bin";ext.mkdir(parents=True)
        root=host/"aarch64-buildroot-linux-gnu/sysroot";root.mkdir(parents=True)
        wrapper=host/"bin/toolchain-wrapper";wrapper.write_bytes(b"fake fixture wrapper");wrapper.chmod(0o755)
        for suffix in ("gcc","g++"):
            n="aarch64-linux-"+suffix;real=ext/("aarch64-buildroot-linux-gnu-"+suffix+".br_real")
            real.write_bytes(b"fake fixture real");real.chmod(0o755)
            (host/"bin"/n).symlink_to("toolchain-wrapper")
            (host/"bin"/(n+".br_real")).symlink_to("../opt/ext-toolchain/bin/"+n+".br_real")
            (ext/(n+".br_real")).symlink_to(real.name)
        self.globals["run"]=lambda cmd,env=None: "aarch64-buildroot-linux-gnu\n" if "-dumpmachine" in cmd else str(root)+"\n"
        gcc,gxx,sysroot,proof=M["exact_toolchain"](build,host)
        self.assertEqual((gcc.name,gxx.name,sysroot),("aarch64-linux-gcc","aarch64-linux-g++",root))
        self.assertEqual(proof["wrapper_sha256"],hashlib.sha256(b"fake fixture wrapper").hexdigest())
        (build/"staging").symlink_to(self.root)
        with self.assertRaises(ValueError):M["exact_toolchain"](build,host)
        (build/"staging").unlink()
        (host/"bin/aarch64-linux-gcc").unlink()
        (host/"bin/aarch64-linux-gcc").symlink_to("/usr/bin/gcc")
        with self.assertRaises(ValueError):M["exact_toolchain"](build,host)

    def test_config_exact_prefix_and_graph_binding(self):
        cfg=self.root/".config";g=self.root/"weston-show-info.json"
        cfg.write_text('BR2_aarch64=y\nBR2_TOOLCHAIN_EXTERNAL_PREFIX="$(ARCH)-linux"\n');g.write_bytes(b"fixture")
        plan={"config_sha256":hashlib.sha256(cfg.read_bytes()).hexdigest(),"graph_file_sha256":hashlib.sha256(g.read_bytes()).hexdigest()}
        self.assertEqual(M["exact_config"](self.root,plan,"lite","weston"),plan["config_sha256"])
        g.write_bytes(b"changed")
        with self.assertRaises(ValueError):M["exact_config"](self.root,plan,"lite","weston")
        g.write_bytes(b"fixture");cfg.write_text('BR2_aarch64=y\nBR2_TOOLCHAIN_EXTERNAL_PREFIX="foreign"\n')
        with self.assertRaises(ValueError):M["exact_config"](self.root,plan,"lite","weston")

if __name__=="__main__":unittest.main()


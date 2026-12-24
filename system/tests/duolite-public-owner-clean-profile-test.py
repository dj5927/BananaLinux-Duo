#!/usr/bin/env python3
import hashlib, importlib.util, json, pathlib, tempfile, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
def load(path):
    s=importlib.util.spec_from_file_location("public_profile",path)
    m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
P=load(ROOT/"tools/duolite/prepare-public-owner-clean-config.py")
class Profile(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=pathlib.Path(self.tmp.name)/"source"; self.root.mkdir()
        for rel in (P.SEED,P.OWNER_GENERATOR,P.MANIFEST):
            (self.root/rel).parent.mkdir(parents=True,exist_ok=True)
            (self.root/rel).write_bytes((ROOT/rel).read_bytes())
    def tearDown(self):self.tmp.cleanup()
    def out(self):return pathlib.Path(self.tmp.name)/"out"
    def test_generation_and_guard(self):
        o=self.out();p=P.generate(self.root,o)
        c=P.owner_generator(self.root);text=p.read_text(encoding="utf-8")
        self.assertEqual(P.configured_cores(text),P.CORES)
        self.assertEqual(len(P.CORES),13)
        self.assertTrue(all(k+"=y" not in text.splitlines() for k in c.DISABLED))
        self.assertIn(c.FLAG+"=y",text.splitlines())
        self.assertIn(c.FAKEROOT,text.splitlines());self.assertIn(c.POSTIMAGE,text.splitlines())
        cfg=o/".config";cfg.write_text(text)
        self.assertTrue(P.verify(self.root,cfg)) # fixture, not actual Kconfig output
        for key in ("BR2_PACKAGE_LIBRETRO_KAIRO98","BR2_PACKAGE_LIBRETRO_MUPEN64PLUS_NEXT","BR2_PACKAGE_ROCKNIX_EXTRA_FIRMWARE"):
            cfg.write_text(text+"\n"+key+"=y\n")
            with self.assertRaises(ValueError):P.verify(self.root,cfg)
        cfg.write_text(text)
        (o/c.SENTINEL).unlink()
        with self.assertRaises(ValueError):P.verify(self.root,cfg)
    def test_omission_refused(self):
        m=json.loads((self.root/P.MANIFEST).read_text(encoding="utf-8"))
        path=self.root/m["omitted"][0]["path"];path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text("must not be copied")
        with self.assertRaises(ValueError):P.generate(self.root,self.out())
    def test_seed_tamper(self):
        p=self.root/P.SEED;p.write_text(p.read_text(encoding="utf-8")+"\n")
        with self.assertRaises(ValueError):P.generate(self.root,self.out())
    def test_private_workflow_dir(self):
        (self.root/".github/workflows").mkdir(parents=True)
        with self.assertRaises(ValueError):P.generate(self.root,self.out())
if __name__=="__main__":unittest.main()

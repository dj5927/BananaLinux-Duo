#!/usr/bin/env python3
"""Test-only Kyuhachi owner route fixtures; no games, lease, or real devices."""
import importlib.util,os,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/"rootfs/usr/libexec/banana"
def load_storage():
    spec=importlib.util.spec_from_file_location("storage",ROOT/"standalone_storage.py")
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
class Owner(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
    def put(self,name,data,mode=0o644):
        p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(data);p.chmod(mode);return p
    def test_storage_separate_no_symlink(self):
        g=load_storage();key="a"*64;data=self.root/"data";data.mkdir()
        old=data/"states/pc98/kyuhachi"/key;old.mkdir(parents=True);(old/"original").write_bytes(b"preserve")
        work=g.kyuhachi_owner_test(data,key)
        self.assertEqual(work,data/"banana/owner-sa-test/kyuhachi")
        self.assertTrue((work/"states"/key).is_dir());self.assertTrue((work/"disks").is_dir())
        self.assertEqual((old/"original").read_bytes(),b"preserve")
        self.assertEqual(g.kyuhachi_owner_test(data,key),work)
        with self.assertRaises(ValueError):g.kyuhachi_owner_test(data,"bad")
        other=self.root/"other";other.mkdir()
        (work/"disks").rmdir();(work/"disks").symlink_to(other,target_is_directory=True)
        with self.assertRaises(OSError):g.kyuhachi_owner_test(data,key)
        self.assertEqual(list(other.iterdir()),[])
    def test_actual_wrapper_preflight(self):
        self.put("etc/banana/board","duolite\n")
        runtime="usr/lib/banana/kyuhachix/runtime-0.8.1-duolite"
        self.put(runtime+"/trial-ready","kyuhachi-duolite-stock-sdl-package-v2\n")
        self.put(runtime+"/kyuhachi-x","#!/bin/sh\nprintf '%s\\n' \"$BANANA_KYUHACHI_LITE_SESSION:$SDL_VIDEODRIVER:$SDL_BANANA_PANELS:$SDL_BANANA_TOP:$SDL_BANANA_TOP_LOGICAL\" \"$BANANA_KYUHACHI_LITE_SOURCE\" \"$BANANA_KYUHACHI_LITE_SAVE_ROOT\" \"$BANANA_KYUHACHI_PROFILE\"\n",0o755)
        self.put("usr/libexec/banana/duolite-launch-hardware",
                 "duo_kyuhachi_owner_test(){ [ \"$TEST_OWNER\" = yes ]; }\nduo_top_lease(){ [ \"$TEST_LEASE\" = yes ]; }\n")
        self.put("usr/libexec/banana/standalone_storage.py",(ROOT/"standalone_storage.py").read_text())
        self.put("usr/libexec/banana/sa-settings-kyuhachi.py",(ROOT/"sa-settings-kyuhachi.py").read_text())
        self.put("usr/libexec/banana/emulator-defaults","face_layout(){ printf xbox; }\n")
        self.put("usr/bin/bananafront","#!/bin/sh\n[ \"$TEST_PROBE\" = yes ]\n",0o755)
        (self.root/"data").mkdir();self.put("run/banana/.keep","")
        for f in ("retroarch.cmd","retroarch.out"):os.mkfifo(self.root/"run/banana"/f)
        rom=self.put("data/game.hdi","synthetic-disk")
        src=(ROOT/"run-kyuhachi").read_text()
        # Remap only fixed absolute paths; Python remains fixture host.
        for prefix in ("/etc/banana/","/usr/lib/banana/","/usr/libexec/banana/","/usr/bin/bananafront","/run/banana/","/data \"$key\"","/data/banana/settings.conf","/data/banana --game"):
            src=src.replace(prefix,str(self.root)+prefix)
        script=self.put("run-kyuhachi",src,0o755)
        env={**os.environ,"BANANA_KYUHACHI_OWNER_TEST_SESSION":"duolite-kyuhachi-owner-test-v1",
             "BANANA_RA_CMD":str(self.root/"run/banana/retroarch.cmd"),"BANANA_RA_OUT":str(self.root/"run/banana/retroarch.out"),
             "BANANA_TOUCH_TOP":"4a88000.i2c","BANANA_TOUCH":"4c80000.i2c","BANANA_KYUHACHI_BANANA_MENU":"1",
             "TEST_OWNER":"yes","TEST_LEASE":"yes","TEST_PROBE":"yes"}
        def run(**e):return subprocess.run(["sh",str(script),str(rom)],env={**env,**e},capture_output=True,text=True)
        for e in ({"TEST_OWNER":"no"},{"TEST_LEASE":"no"},{"TEST_PROBE":"no"},{"BANANA_TOUCH_TOP":"4c80000.i2c"},{"BANANA_KYUHACHI_OWNER_TEST_SESSION":""}):
            self.assertNotEqual(run(**e).returncode,0)
            self.assertFalse((self.root/"data/banana/owner-sa-test").exists())
        result=run();self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("kyuhachi-lite-private-v1:dummy:top:DSI-1:640x480",result.stdout)
        self.assertIn(str(rom),result.stdout);self.assertIn("owner-sa-test/kyuhachi/disks",result.stdout)
        self.assertEqual(rom.read_text(),"synthetic-disk")
    def test_owner_profile_isolation(self):
        import json
        data=self.root/"data/banana";data.mkdir(parents=True)
        old=self.put("data/banana/kyuhachix/profiles/default.json",'{"shader":"crt","fpsd":"0","bios":"shared"}')
        helper=ROOT/"sa-settings-kyuhachi.py"
        def run(action,extra=()):
            return subprocess.run(["python3",str(helper),action,"--owner-lite","--system","pc98","--data",str(data),*extra],capture_output=True,text=True)
        result=run("view");self.assertEqual(result.returncode,0,result.stderr)
        self.assertNotIn('"key": "bios"',result.stdout);self.assertNotIn('"key": "shader"',result.stdout)
        self.assertIn('fpsd',result.stdout);self.assertIn('cpuspd',result.stdout)
        self.assertNotEqual(run("batch",("--edits",'{"values":{"shader":"crt"}}')).returncode,0)
        result=run("batch",("--edits",'{"values":{"fpsd":"1","cpuspd":"0","fit":"1610"}}'));self.assertEqual(result.returncode,0,result.stderr)
        launched=run("launch");self.assertEqual(launched.returncode,0,launched.stderr)
        self.assertEqual(set(launched.stdout.splitlines()),{"fpsd=1","cpuspd=0","fit=1610"})
        self.assertEqual(json.loads(old.read_text()),{"shader":"crt","fpsd":"0","bios":"shared"})
if __name__=="__main__":unittest.main()

#!/usr/bin/env python3
"""Native owner route gate and parent wrapper tests; no DRM or actual game."""
from pathlib import Path
import hashlib, importlib.util, json, os, shutil, struct, subprocess, tempfile, unittest
ROOT=Path(__file__).resolve().parents[2]
BOARD=ROOT/"buildroot/board/duolite"
PACKAGE=ROOT/"buildroot/package/duo-easyrpg-player"
spec=importlib.util.spec_from_file_location("qual",BOARD/"qualify-systems.py")
Q=importlib.util.module_from_spec(spec);spec.loader.exec_module(Q)
ROM="/data/roms/easyrpg/_한글 - 게임/한글.ZIP"

class Owner(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix="easyrpg-owner-")
        self.work=Path(self.temp.name);self.root=self.work/"root";self.root.mkdir()
    def tearDown(self):self.temp.cleanup()
    def put(self,name,data,mode=0o644):
        f=self.root/name;f.parent.mkdir(parents=True,exist_ok=True)
        f.write_bytes(data.encode() if isinstance(data,str) else data);f.chmod(mode);return f
    def test_absent_physical_receipt_keeps_stock_hidden(self):
        self.put("usr/libexec/banana/run-rpg","#!/bin/sh\n",0o755)
        self.put("usr/libexec/banana/run-rpg-duolite","#!/bin/sh\n",0o755)
        self.put(Q.EASYRPG_PACKAGE,"duolite-easyrpg-stock-sdl-v1\n")
        elf=b"\x7fELF\x02\x01"+bytes(10)+struct.pack("<HH",3,183)
        self.put(Q.EASYRPG_PLAYER,elf,0o755);self.put(Q.EASYRPG_SDL,elf,0o755);self.put("usr/bin/bananafront",elf,0o755)
        registry="[easyrpg]\nrun = /usr/libexec/banana/run-rpg easyrpg %ROM%\n[mkxp]\nrun = /usr/libexec/banana/run-rpg mkxp %ROM%\n"
        for enabled in (False,True):
            _,hidden=Q.render(registry,self.root,easyrpg_enabled=enabled)
            self.assertIn("easyrpg",hidden);self.assertIn("mkxp",hidden)
        # Even a marker alone, stale package, or card-only payload is not qualification.
        self.put(Q.EASYRPG_OWNER,"duolite-easyrpg-owner-v1\n")
        self.assertFalse(Q.easyrpg_qualified(self.root))
    def test_wrapper_requires_owner_session_touch_and_probe(self):
        for n,v in (("board","duolite\n"),("update-family","duolite-rgds-v1\n"),("duolite-easyrpg-owner-qualified","duolite-easyrpg-owner-v1\n")):
            self.put("etc/banana/"+n,v)
        self.put(Q.EASYRPG_RECEIPT,"{}")
        self.put(Q.EASYRPG_PACKAGE,"duolite-easyrpg-stock-sdl-v1\n")
        self.put(Q.EASYRPG_PLAYER,"#!/bin/sh\n",0o755)
        self.put("usr/libexec/banana/duolite-launch-hardware","duo_top_lease(){ [ \"$TEST_LEASE\" = yes ]; }\nduo_owner_sa_test(){ [ \"$TEST_OWNER\" = yes ]; }\n")
        self.put("usr/libexec/banana/emulator-defaults","face_layout(){ printf '%s' \"$TEST_FACE\"; }\n")
        self.put("usr/bin/bananafront","#!/bin/sh\n[ \"$TEST_PROBE\" = yes ]\n",0o755)
        common=self.put("usr/libexec/banana/run-rpg","#!/bin/sh\nprintf '%s\\n' \"$SDL_VIDEODRIVER:$SDL_BANANA_PANELS:$SDL_BANANA_TOP:$SDL_GAMECONTROLLERCONFIG_FILE\" \"$@\"\n",0o755)
        self.put("proc/self/mountinfo","30 20 179:2 / / ro - squashfs /dev/mmcblk0p2 ro\n")
        self.put("run/banana/placeholder","")
        script=(PACKAGE/"run-rpg-duolite").read_text()
        # Only the shell fixture's paths are remapped; no real /run or /data.
        for prefix in ("/etc/banana/","/usr/lib/banana/","/usr/share/banana/","/usr/libexec/banana/","/usr/bin/","/proc/self/","/run/banana/"):
            script=script.replace(prefix,str(self.root)+prefix)
        wrapper=self.work/"wrapper";wrapper.write_text(script);wrapper.chmod(0o755)
        fifo=self.root/"run/banana/retroarch.cmd"
        os.mkfifo(fifo)
        env=dict(os.environ,TEST_LEASE="yes",TEST_PROBE="yes",TEST_FACE="xbox",
                 BANANA_DUO_EASYRPG_SESSION="duolite-easyrpg-owner-v1",BANANA_TOUCH_TOP="4a88000.i2c",
                 BANANA_TOUCH="4c80000.i2c",BANANA_RA_CMD=str(fifo))
        def invoke(game=ROM,**overrides):
            e={**env,**overrides}
            return subprocess.run(["sh","-c",'export BANANA_SA_PAUSE_FILE="$1/run/banana/rpg-pause-$$"; exec "$2" easyrpg "$3"',
                "fixture",str(self.root),str(wrapper),game],env=e,capture_output=True,text=True)
        result=invoke();self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("dummy:top:DSI-1:",result.stdout)
        self.assertIn("gamecontrollerdb-duolite-xbox.txt",result.stdout)
        self.assertIn(ROM,result.stdout)
        for overrides in ({"TEST_LEASE":"no"},{"TEST_PROBE":"no"},{"BANANA_DUO_EASYRPG_SESSION":""},
                          {"BANANA_TOUCH_TOP":"4c80000.i2c"},{"BANANA_TOUCH":"4a88000.i2c"}):
            result=invoke(**overrides);self.assertNotEqual(result.returncode,0)
            self.assertNotIn(ROM,result.stdout)
        (self.root/Q.EASYRPG_OWNER).unlink()
        self.assertNotEqual(invoke().returncode,0)
        test={"BANANA_DUO_EASYRPG_SESSION":"duolite-easyrpg-owner-test-v1","TEST_OWNER":"yes"}
        self.assertEqual(invoke(**test).returncode,0)
        for changed in ({"TEST_OWNER":"no"},{"TEST_LEASE":"no"},{"TEST_PROBE":"no"}):
            self.assertNotEqual(invoke(**{**test,**changed}).returncode,0)
        self.assertNotEqual(invoke(game="/data/roms/easyrpg/test/RPG_RT.ldb",**test).returncode,0)
    def test_owner_test_marker_fail_closed(self):
        self.put("etc/banana/board","duolite\n")
        self.put("etc/banana/update-family","duolite-rgds-v1\n")
        self.put("proc/self/mountinfo","30 20 179:2 / / ro - squashfs /dev/mmcblk0p2 ro\n")
        marker=self.put("etc/banana/owner-local-test-only","duolite-owner-local-sd-test-not-ota-v1.0\n")
        test=self.put("etc/banana/duolite-owner-sa-test","duolite-owner-sa-test-v1\nbananads\neasyrpg\n")
        source=(ROOT/"system/rootfs/usr/libexec/banana/duolite-launch-hardware").read_text()
        for prefix in ("/etc/banana/","/proc/self/"):
            source=source.replace(prefix,str(self.root)+prefix)
        fixture=self.work/"marker-check"
        # Simulate root-owned immutable inode metadata, retaining actual mode,
        # regular/symlink and byte checks in the real gate.
        fixture.write_text('stat(){ printf "%s:%s:" "${TEST_UID:-0}" 0; /usr/bin/stat -c %a "$3"; }\n'+source+'\nduo_owner_sa_test\n')
        def run(**env):return subprocess.run(["sh",str(fixture)],env={**os.environ,**env},capture_output=True,text=True).returncode
        self.assertEqual(run(),0)
        self.assertNotEqual(run(TEST_UID="1000"),0)
        test.chmod(0o666);self.assertNotEqual(run(),0);test.chmod(0o644)
        test.write_text("duolite-owner-sa-test-v1\nbananads\neasyrpg\nextra\n");self.assertNotEqual(run(),0)
        test.write_text("duolite-owner-sa-test-v1\nbananads\neasyrpg\n")
        marker.unlink();self.assertNotEqual(run(),0)
        marker.write_text("duolite-owner-local-sd-test-not-ota-v1.0\n")
        self.put("etc/banana/update-enabled","yes");self.assertNotEqual(run(),0)
    def test_old_direct_launch_refused_on_lite(self):
        self.put("etc/banana/board","duolite\n")
        source=(ROOT/"system/rootfs/usr/libexec/banana/run-rpg").read_text()
        source=source.replace("/etc/banana/",str(self.root)+"/etc/banana/")
        launch=self.work/"run-rpg";launch.write_text(source)
        r=subprocess.run(["sh",str(launch),"easyrpg",ROM],capture_output=True,text=True)
        self.assertEqual(r.returncode,4);self.assertIn("qualified parent launcher required",r.stderr)

if __name__=="__main__":unittest.main(verbosity=2)

#!/usr/bin/env python3
"""Exercise actual launcher and post-build commands only against a fake target."""
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "system/rootfs/usr/libexec/banana"
BOARD = ROOT / "buildroot/board/duolite"


class FacePolicy(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)

    def put(self, path, text, executable=False):
        f = self.dir / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text)
        if executable:
            f.chmod(0o755)
        return f

    def launch(self, board, system, layout):
        t = self.dir
        pref = Path("usr/libexec/banana")
        for name in ("run-retroarch","emulator-defaults","duolite-launch-hardware","raw-console-saves.py"):
            script = (TOOLS / name).read_text()
            script = re.sub(r"(?<![a-zA-Z0-9_])/(data|run|etc|usr|proc|sys)(?=/|\b)",
                            lambda m: str(t)+m.group(),script)
            self.put(pref/name,script,True)
        for name, body in {
             "ra-secrets":":",
             "one-panel":"one_panel_dark() { :; }; one_panel_restore() { :; }",
             "shader-look":":",
             "board":f"echo {board}"}.items():
            self.put(pref/name,"#!/bin/sh\n"+body+"\n",True)
        self.put("usr/bin/sync","#!/bin/sh\nexit 0\n",True)
        self.put("usr/bin/python3",'#!/bin/sh\nexec /usr/bin/python3 "$@"\n',True)
        self.put("usr/bin/banana-perf","#!/bin/sh\nexit 0\n",True)
        self.put("usr/bin/retroarch",'''#!/bin/sh
echo "${BANANA_DUOLITE_RA_FACE_LAYOUT:-unset}" > "$FIXTURE/policy"
while [ "$#" -gt 0 ]; do
  if [ "$1" = --appendconfig ]; then
    shift
    old="$IFS"; IFS='|'
    for f in $1; do [ -f "$f" ] && cat "$f"; done > "$FIXTURE/generated"
    IFS="$old"
  fi
  shift
done
exit 0
''',True)
        self.put("usr/share/banana/portmaster/gamecontrollerdb-duolite.txt",
                 (BOARD/"rootfs/usr/share/banana/portmaster/gamecontrollerdb-duolite.txt").read_text())
        self.put("etc/banana/board",board+"\n")
        self.put("etc/banana/retroarch.cfg",'menu_driver = "ozone"\n')
        self.put("data/banana/settings.conf",f"face_layout = {layout}\nra_frontend = retroarch\n"
                 f"ra_swap_ab.{system}=on\nra_btn_l2.{system}=save\n")
        self.put("data/retroarch/.banana-defaults-1","")
        cfg = self.put("data/retroarch/retroarch.cfg",'input_player1_b_btn = "7"\n')
        self.put("usr/lib/libretro/test_libretro.so","")
        remap = self.put("data/retroarch/remaps/test/test.rmp",'input_player1_btn_a = "10"\n'
                         'input_player1_btn_l = "8"\n')
        old = remap.read_bytes()
        self.put("run/banana/.created","")
        flags = ["test",str(t/"demo.zip")] if system else ["--menu"]
        result = subprocess.run([str(t / pref/"run-retroarch"),*flags], text=True, capture_output=True, timeout=10,
                                env=dict(os.environ,FIXTURE=str(t),PATH=str(t/"usr/bin")+":/usr/bin:/bin",
                                         BANANA_SYSTEM=system,BANANA_DUOLITE_RA_FACE_LAYOUT="stale"))
        self.assertEqual(result.returncode,0,result)
        self.assertEqual(remap.read_bytes(),old)
        self.assertIn('input_player1_b_btn = "7"',cfg.read_text())
        self.assertFalse((t/"run/banana/retroarch-buttons.cfg").exists())
        return (t/"policy").read_text().strip(),(t/"generated").read_text(),cfg.read_text()

    def test_duo_nintendo_game_no_launcher_double_swap(self):
        mode,append,cfg = self.launch("duolite","nes","nintendo")
        self.assertEqual(mode,"nintendo")
        self.assertNotRegex(append,r"input_player1_[abxy]_btn")
        self.assertIn('input_player1_l2_btn = "30"',append)
        self.assertIn('input_joypad_driver = "sdl2"',append)

    def test_duo_xbox_and_n64_one_stick(self):
        mode,append,cfg = self.launch("duolite","n64","xbox")
        self.assertEqual(mode,"xbox")
        self.assertNotRegex(append,r"input_player1_[abxy]_btn|input_player1_analog_dpad_mode")
        self.assertRegex(cfg,r'joypad_autoconfig_dir = ".*autoconfig-one-stick"')

    def test_duo_individual_and_app_reset_policy(self):
        mode,append,_ = self.launch("duolite","nes","individual")
        self.assertEqual(mode,"unset")
        for name,value in zip("abxy",(1,0,3,2)):
            self.assertIn(f'input_player1_{name}_btn = "{value}"',append)
        mode,append,_ = self.launch("duolite","","xbox")
        self.assertEqual(mode,"unset")
        self.assertNotRegex(append,r"input_player1_[abxy]_btn")

    def test_original_rgds_policy_unchanged(self):
        mode,append,_ = self.launch("rgds","psx","nintendo")
        self.assertEqual(mode,"unset")
        for name,value in zip("abxy",(1,0,2,3)):
            self.assertIn(f'input_player1_{name}_btn = "{value}"',append)

    def test_sdl_profile_installs_in_both_trees(self):
        # Execute the actual installation region with a temporary fake root.
        text = (BOARD/"post-build.sh").read_text()
        a = text.index('mkdir -p "$T/usr/share/libretro/autoconfig/sdl2"')
        b = text.index("printf 'NAME=",a)
        subprocess.run(["sh","-ec",text[a:b]],check=True,
                       env=dict(os.environ,T=str(self.dir),HERE=str(BOARD)))
        d = self.dir/"usr/share/libretro"
        full = (d/"autoconfig/sdl2/retroid-duolite.cfg").read_text().splitlines()
        single = (d/"autoconfig-one-stick/sdl2/retroid-duolite.cfg").read_text().splitlines()
        self.assertEqual([s for s in full if not re.match(r"^input_r_[xy]_",s)],single)
        self.assertEqual(len(full)-len(single),4)
        for key,value in zip("abxy",(0,1,2,3)):
            self.assertIn(f'input_{key}_btn = "{value}"',single)
        self.assertIn('input_r2_axis = "+5"',single)
        for line in ('input_enable_hotkey_btn = "5"','input_exit_emulator_btn = "6"'):
            self.assertIn(line,full)
            self.assertIn(line,single)



if __name__=="__main__":
    unittest.main()

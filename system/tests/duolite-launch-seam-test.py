#!/usr/bin/env python3
"""Run the actual .41 launchers on a disposable card with emulators mocked at exec."""
from pathlib import Path
import os
import re
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
LIB=ROOT/'system/rootfs/usr/libexec/banana'
ETC=ROOT/'system/rootfs/etc/banana'

class DuoLaunch(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='duo-launch-')
        self.addCleanup(self.temp.cleanup)
        self.r=Path(self.temp.name)
        for p in ('data/banana','data/retroarch','data/retroarch/cores','data/roms/nes','data/saves','data/saves/psx','run/banana','etc/banana','cores','lib','bin','usr/share/banana'):
            (self.r/p).mkdir(parents=True)
        self.rom=self.r/'data/roms/nes/local.nes'
        self.rom.write_bytes(b'portable launch fixture')
        self.put('etc/banana/board','duolite\n')
        self.put('etc/banana/settings.conf','ra_frontend = retroarch\n')
        self.put('data/banana/settings.conf','ra_frontend = bananafront\nconsole_raw_saves = on\ncore.nes = banananes\n')
        self.put('data/banana/emulator-defaults.conf','nes.core.nes = banananes\nnes.ra_shader = off\n')
        self.put('etc/banana/retroarch.cfg',self.localize((ETC/'retroarch.cfg').read_text()))
        self.put('data/retroarch/retroarch.cfg',self.localize((ETC/'retroarch.cfg').read_text()))
        for c in ('banananes','fceumm'):
            self.put(f'cores/{c}_libretro.so','fixture core')
        self.put('data/retroarch/cores/foreign_libretro.so','foreign core')
        for f in ('run-retroarch','run-bananafront','emulator-defaults','duolite-launch-hardware','raw-console-saves.py','ps1-lite-storage.py','ps1-save-lock.py','kairo98-lite-storage.py'):
            self.put('lib/'+f,self.localize((LIB/f).read_text()))
        self.put('lib/board','#!/bin/sh\ncat "$TEST_ROOT/etc/banana/board"\n')
        self.put('lib/ra-secrets','#!/bin/sh\nexit 0\n')
        self.put('lib/shader-look',self.localize((LIB/'shader-look').read_text()))
        self.put('lib/one-panel','one_panel_dark() { echo "$1" > "$TEST_ROOT/one-panel"; }\none_panel_restore() { :; }\n')
        self.put('bin/sync','#!/bin/sh\nexit 0\n')
        self.put('lib/ra-settings-launch',self.localize(r'''ra_profile_prepare() {
    printf '%s\n' "$@" > "$TEST_ROOT/profile"
    BANANA_RA_PROFILE_CONFIG=/run/banana/profile-config
    BANANA_RA_PROFILE_APPEND=/run/banana/profile-append.cfg
    mkdir -p "$BANANA_RA_PROFILE_CONFIG"
    printf '%s\n' 'audio_latency = "87"' 'video_rotation = "0"' 'savestate_auto_save = "true"' > "$BANANA_RA_PROFILE_APPEND"
}
ra_profile_override() {
    case "$1" in fps_show) printf "%s" "${TEST_FPS_OVERRIDE:-}" ;; ra_shader) printf "%s" "${TEST_SHADER_OVERRIDE:-}" ;; esac
}
'''))
        self.put('bin/retroarch',r'''#!/bin/sh
printf '%s\n' "$@" > "$TEST_ROOT/ra"
printf '%s\n' "${BANANA_DUO_MENU_HOST:-}" > "$TEST_ROOT/ra-menu-host"
printf '%s\n' "${BANANA_DUO_OSD_PORTRAIT:-}" > "$TEST_ROOT/ra-osd-portrait"
while [ "$#" -gt 0 ]; do
    if [ "$1" = --appendconfig ]; then
        shift
        oldIFS=$IFS; IFS='|'
        for f in $1; do [ ! -f "$f" ] || cat "$f"; done > "$TEST_ROOT/ra-append"
        IFS=$oldIFS
    fi
    shift
done
if [ "${RA_FAIL:-0}" != 0 ]; then
    printf '%s\n' '[INFO] [ALSA] Duo audio drop_ms=0 close_ms=1200' > "$TEST_ROOT/run/banana/retroarch.log"
fi
exit "${RA_FAIL:-0}"
''')
        self.put('bin/bananafront',r'''#!/bin/sh
if [ "$1" = --duo-display-probe ]; then
    echo probe >> "$TEST_ROOT/probe"
    exit "${PROBE_FAIL:-0}"
fi
printf '%s\n' "$@" > "$TEST_ROOT/bf"
printf '%s\n' "${BANANAFRONT_DUOLITE_PORTRAIT:-}" > "$TEST_ROOT/bf-portrait"
printf '%s:%s\n' "${BANANAFRONT_DUOLITE_PAD:-}" "${BANANA_FACE_LAYOUT:-}" > "$TEST_ROOT/bf-layout"
printf '%s\n' "${BANANAFRONT_START_FPS:-}" > "$TEST_ROOT/bf-fps"
exit "${BF_FAIL:-0}"
''')
        self.put('fake-lease','fixture descriptor')
        self.fd=os.open(self.r/'fake-lease',os.O_RDONLY)
        self.addCleanup(os.close,self.fd)
        self.cmd=self.r/'run/banana/cmd'
        self.out=self.r/'run/banana/out'
        os.mkfifo(self.cmd); os.mkfifo(self.out)
        self.cmdfd=os.open(self.cmd,os.O_RDWR | os.O_NONBLOCK)
        self.outfd=os.open(self.out,os.O_RDWR | os.O_NONBLOCK)
        self.addCleanup(os.close,self.cmdfd); self.addCleanup(os.close,self.outfd)
        self.env=dict(os.environ, PATH=f'{self.r}/bin:'+os.environ['PATH'], TEST_ROOT=str(self.r),
             BANANA_SYSTEM='nes', BANANA_ROM=str(self.rom), BANANA_TOP='DSI-1',BANANA_BOTTOM='DP-1',
             BANANA_TOP_ROTATION='270',BANANA_DRM_LEASE_FD=str(self.fd), BANANA_RA_CMD=str(self.cmd),
             BANANA_RA_OUT=str(self.out), BANANA_DUO_MENU_HOST='1', BANANAFRONT_BORDER='off',
             BANANAFRONT_SHADER='', BANANAFRONT_BIN=str(self.r/'bin/bananafront'))

    def localize(self,s):
        paths={'/data':self.r/'data','/run/banana':self.r/'run/banana','/etc/banana':self.r/'etc/banana',
               '/usr/libexec/banana':self.r/'lib','/usr/lib/libretro':self.r/'cores',
               '/usr/bin/bananafront':self.r/'bin/bananafront','/usr/bin/banana-perf':self.r/'bin/banana-perf','/usr/share/banana':self.r/'usr/share/banana', '/usr/share/libretro':self.r/'usr/share/libretro'}
        p=re.compile('|'.join(re.escape(x)+r'(?![a-zA-Z0-9_-])' for x in paths))
        return p.sub(lambda match:str(paths[match.group()]),s)

    def put(self,name,content):
        p=self.r/name
        p.write_text(content)
        p.chmod(0o755)

    def run_game(self,launcher='run-retroarch',args=None,result=0,**env):
        res=subprocess.run([str(self.r/'lib'/launcher),*(args or ['fceumm',str(self.rom)])],
            env=dict(self.env,**env), pass_fds=(self.fd,self.cmdfd,self.outfd),
            capture_output=True,text=True,timeout=10)
        self.assertEqual(res.returncode,result,res.stderr+res.stdout)
        return res

    def contents(self,name):
        return (self.r/name).read_text()

    def test_fallback_keeps_per_game_profile_and_save_scope(self):
        attempt=self.run_game(PROBE_FAIL='1')
        self.assertIn('preflight failed',attempt.stderr)
        self.assertIn('retroarch\nbanananes\n',self.contents('profile'))
        cfg=self.contents('ra-append')
        self.assertIn('audio_latency = "87"',cfg)
        self.assertIn('savestate_auto_save = "true"',cfg)
        self.assertIn(f'savefile_directory = "{self.r}/data/saves/nes"',cfg)
        self.assertTrue(cfg.rfind('video_rotation = "1"') > cfg.rfind('video_rotation = "0"'))
        self.assertIn('input_menu_toggle = "nul"',cfg)
        self.assertEqual(self.contents('ra-osd-portrait'),'1\n')
        self.assertIn('config_save_on_exit = "false"',cfg)
        self.assertEqual(os.read(self.outfd,4096),b'BANANA_DUO_MENU_ROUTE RETROARCH\n')
        self.assertFalse((self.r/'bf').exists())
        self.assertFalse(list((self.r/'run/banana').glob('retroarch-duolite.*')))
        self.assertFalse((self.r/'data/retroarch/.banana-console-save-dir.keep').exists())

    def test_duolite_shader_profile_priority_and_missing_asset(self):
        self.put('data/banana/settings.conf','ra_frontend = retroarch\nra_shader = sharp\nconsole_raw_saves = on\n')
        self.put('data/banana/emulator-defaults.conf','nes.ra_shader = lcd\n')
        self.put('etc/banana/systems.conf','[nes]\ndisplay = console\n')
        shader=self.r/'usr/share/libretro/shaders/glsl'
        for rel in ('handheld/zfast-lcd','crt/zfast-crt','interpolation/sharp-bilinear-simple'):
            path=shader/(rel+'.glslp'); path.parent.mkdir(parents=True,exist_ok=True); path.write_text('fixture')
        card=self.r/'data/retroarch/config';card.mkdir(parents=True,exist_ok=True)
        global_shader=card/'global.glslp';global_shader.write_text('custom kept')
        marker=self.r/'data/banana/.ra-shader';marker.write_text('custom marker')
        self.run_game()
        self.assertIn('video_shader = "'+str(shader/'handheld/zfast-lcd.glslp')+'"',self.contents('ra-append'))
        self.run_game(TEST_SHADER_OVERRIDE='auto')
        self.assertIn('video_shader = "'+str(shader/'crt/zfast-crt.glslp')+'"',self.contents('ra-append'))
        (shader/'crt/zfast-crt.glslp').unlink()
        failed=self.run_game(TEST_SHADER_OVERRIDE='auto')
        self.assertIn('preset unavailable',failed.stderr)
        self.assertTrue(self.contents('ra-append').rstrip().endswith('video_shader_enable = "false"'))
        self.assertEqual(global_shader.read_text(),'custom kept')
        self.assertEqual(marker.read_text(),'custom marker')
        self.put('data/banana/emulator-defaults.conf','nes.ra_shader = inherit\n')
        self.run_game()
        self.assertIn('video_shader = "'+str(shader/'interpolation/sharp-bilinear-simple.glslp')+'"',self.contents('ra-append'))


    def test_retroarch_error_status_keeps_cleanup_sync_and_exit_phases(self):
        self.put('data/banana/settings.conf','ra_frontend = retroarch\nconsole_raw_saves = on\n')
        self.put('bin/sync','#!/bin/sh\necho sync >> "$TEST_ROOT/sync-called"\n')
        res=self.run_game(RA_FAIL='139',result=139)
        self.assertIn('Duo exit phase=child-reaped ',res.stderr)
        self.assertIn('status=139',res.stderr)
        self.assertIn('[ALSA] Duo audio drop_ms=0 close_ms=1200',res.stderr)
        self.assertLess(res.stderr.index('phase=child-reaped'),res.stderr.index('phase=sync-begin'))
        self.assertLess(res.stderr.index('phase=sync-begin'),res.stderr.index('phase=sync-done'))
        self.assertTrue((self.r/'sync-called').exists())
        self.assertFalse((self.r/'data/retroarch/.banana-console-save-dir.keep').exists())
        self.assertFalse(list((self.r/'run/banana').glob('retroarch-duolite.*')))
    def test_auto_uses_qualified_bananafront_and_preserves_effective_core(self):
        self.put('data/banana/settings.conf','ra_frontend = auto\ncore.nes = banananes\n')
        self.run_game()
        self.assertEqual(self.contents('probe'),'probe\n')
        self.assertIn(str(self.r/'cores/banananes_libretro.so'),self.contents('bf'))
        self.assertFalse((self.r/'ra').exists())

    def test_explicit_system_retroarch_beats_global_bananafront(self):
        self.put('data/banana/emulator-defaults.conf','nes.ra_frontend = retroarch\n')
        self.run_game()
        self.assertFalse((self.r/'bf').exists())
        self.assertFalse((self.r/'probe').exists())
        self.assertIn(str(self.r/'cores/banananes_libretro.so'),self.contents('ra'))

    def test_auto_hardcore_and_no_lease_use_retroarch(self):
        self.put('data/banana/settings.conf','ra_frontend = auto\n')
        cfg=self.r/'data/retroarch/retroarch.cfg'
        cfg.write_text(cfg.read_text().replace('cheevos_hardcore_mode_enable = "false"', 'cheevos_hardcore_mode_enable = "true"')+'\ncheevos_hardcore_mode_enable = "true"\n')
        self.run_game()
        self.assertFalse((self.r/'probe').exists())
        self.assertFalse((self.r/'bf').exists())
        self.assertTrue((self.r/'ra').exists())
        cfg.write_text(cfg.read_text().replace('cheevos_hardcore_mode_enable = "true"', 'cheevos_hardcore_mode_enable = "false"'))
        self.run_game(BANANA_DRM_LEASE_FD='')
        self.assertFalse((self.r/'probe').exists())
        self.assertFalse((self.r/'bf').exists())

    def test_fresh_immutable_default_only(self):
        image=self.r/'etc/banana/settings.conf'
        card=self.r/'data/banana/settings.conf'
        old=card.read_bytes()
        image.write_text((ETC/'settings.conf').read_text())
        lines=(ROOT/'buildroot/board/duolite/post-build.sh').read_text().splitlines()
        command=next(x for x in lines if x.startswith("sed -i 's/^ra_frontend"))
        subprocess.run(['sh','-ec',command],check=True,env={**os.environ,'T':str(self.r)})
        self.assertIn('ra_frontend = bananafront',image.read_text().splitlines())
        self.assertEqual(card.read_bytes(),old)
        self.assertIn('ra_frontend = auto',(ETC/'settings.conf').read_text().splitlines())
        self.put('data/banana/settings.conf','core.nes = banananes\n')
        self.run_game()
        self.assertTrue((self.r/'bf').exists())
        self.assertFalse((self.r/'ra').exists())

    def test_exact_effective_core_and_bf_crash_never_replays(self):
        self.run_game(result=42,BF_FAIL='42')
        self.assertEqual(self.contents('probe'),'probe\n')
        self.assertIn(str(self.r/'cores/banananes_libretro.so'),self.contents('bf'))
        self.assertIn('bananafront\nbanananes\n',self.contents('profile'))
        self.assertEqual(self.contents('bf-portrait'),'1\n')
        self.assertFalse((self.r/'ra').exists())

    def test_lite_fps_startup_global_system_profile_and_no_stale_inheritance(self):
        self.run_game(BANANAFRONT_START_FPS='1')
        self.assertEqual(self.contents('bf-fps'),'0\n')
        cfg=self.r/'data/retroarch/retroarch.cfg'
        cfg.write_text(cfg.read_text()+'\nfps_show = "true"\n')
        self.run_game()
        self.assertEqual(self.contents('bf-fps'),'1\n')
        self.put('data/banana/emulator-defaults.conf','nes.fps_show = false\n')
        self.run_game()
        self.assertEqual(self.contents('bf-fps'),'0\n')
        self.run_game(TEST_FPS_OVERRIDE='true')
        self.assertEqual(self.contents('bf-fps'),'1\n')
        self.run_game(TEST_FPS_OVERRIDE='invalid')
        self.assertEqual(self.contents('bf-fps'),'0\n')
        self.put('etc/banana/board','rgds\n')
        self.run_game(launcher='run-bananafront',BANANAFRONT_START_FPS='1')
        self.assertEqual(self.contents('bf-fps'),'\n')
    def test_lite_bananafront_face_setting_is_passed_once_only(self):
        for value in ('nintendo','xbox','individual','invalid'):
            self.put('data/banana/settings.conf',f'ra_frontend = bananafront\nface_layout = {value}\n')
            self.run_game()
            expected='nintendo' if value=='invalid' else value
            self.assertEqual(self.contents('bf-layout'),f'1:{expected}\n')
        self.put('etc/banana/board','unrecognized\n')
        self.run_game(launcher='run-bananafront',BANANAFRONT_DUOLITE_PAD='1')
        self.assertEqual(self.contents('bf-layout'),':nintendo\n')

    def test_unsupported_core_falls_back_without_probe(self):
        self.run_game(BANANA_GAME_CORE='foreign')
        self.assertIn(str(self.r/'data/retroarch/cores/foreign_libretro.so'),self.contents('ra'))
        self.assertFalse((self.r/'probe').exists())
        self.assertFalse((self.r/'bf').exists())

    def test_private_bf_owner_route_explicit_only_and_isolated_arguments(self):
        # The actual immutable-manifest and path helper has its own filesystem
        # fixtures; mock only its result here to exercise real shell routing.
        for name in ('mednafen_pce_fast','fbneo'):
            self.put('cores/'+name+'_libretro.so','fixture core')
        self.put('lib/bf-owner-test.py',r'''import os,sys
from pathlib import Path
a=sys.argv[1:]
if os.environ.get('TEST_PRIVATE_BF')!='1':sys.exit(69)
if a[0]=='probe' and os.environ.get('TEST_PRIVATE_PROBE_FAIL')=='1':sys.exit(69)
if a[0]=='scope':
    r=Path(os.environ['TEST_ROOT'])/'data';s=a[a.index('--system')+1]
    save=r/'saves'/s/'bananafront-owner-test/core/game'
    state=r/'states'/s/'bananafront-owner-test/core/game'
    bios=r/'bios/bananafront-owner-test/fbneo/game' if s=='fbneo' else ''
    print(str(save)+'|'+str(state)+'|'+str(bios))
''')
        self.put('lib/ra-settings-launch',self.localize(r'''ra_profile_prepare() {
    BANANA_RA_PROFILE_ACTIVE=1
    BANANA_RA_PROFILE_CONFIG=/run/banana/ra-profile-fixture/config
    BANANA_RA_PROFILE_APPEND=/run/banana/ra-profile-fixture/frontend.cfg
    mkdir -p "$BANANA_RA_PROFILE_CONFIG"
    printf '%s\n' 'config_save_on_exit = "false"' > "$BANANA_RA_PROFILE_APPEND"
}
ra_profile_override() { :; }
'''))
        (self.r/'data/roms/pcengine').mkdir();self.put('data/roms/pcengine/game.pce','fixture')
        pce=self.r/'data/roms/pcengine/game.pce'
        self.put('run/banana/resume-once',str(pce)+'\n')
        self.put('data/banana/settings.conf','ra_frontend = bananafront\ncore.pcengine = mednafen_pce_fast\n')
        self.run_game(args=['mednafen_pce_fast',str(pce)],BANANA_SYSTEM='pcengine',BANANA_ROM=str(pce),TEST_PRIVATE_BF='1')
        args=self.contents('bf').splitlines()
        self.assertEqual(args[args.index('--save-dir')+1],str(self.r/'data/saves/pcengine/bananafront-owner-test/core/game'))
        self.assertEqual(args[args.index('--states')+1],str(self.r/'data/states/pcengine/bananafront-owner-test/core/game'))
        self.assertNotIn('--resume-load',args);self.assertEqual(self.contents('run/banana/resume-once'),str(pce)+'\n')
        self.assertFalse((self.r/'ra').exists())
        (self.r/'bf').unlink();self.put('data/banana/settings.conf','ra_frontend = auto\ncore.pcengine = mednafen_pce_fast\n')
        self.run_game(args=['mednafen_pce_fast',str(pce)],BANANA_SYSTEM='pcengine',BANANA_ROM=str(pce),TEST_PRIVATE_BF='1')
        self.assertTrue((self.r/'ra').exists());self.assertFalse((self.r/'bf').exists())
        (self.r/'ra').unlink();self.put('data/banana/settings.conf','ra_frontend = bananafront\ncore.fbneo = fbneo\n')
        (self.r/'data/roms/fbneo').mkdir();self.put('data/roms/fbneo/game.zip','fixture');fb=self.r/'data/roms/fbneo/game.zip'
        self.run_game(args=['fbneo',str(fb)],BANANA_SYSTEM='fbneo',BANANA_ROM=str(fb),TEST_PRIVATE_BF='1')
        args=self.contents('bf').splitlines()
        self.assertEqual(args[args.index('--bios')+1],str(self.r/'data/bios/bananafront-owner-test/fbneo/game'))
        self.assertFalse((self.r/'data/bios/fbneo').exists())
        self.assertFalse((self.r/'ra').exists())
        (self.r/'bf').unlink()
        self.run_game(args=['fbneo',str(fb)],BANANA_SYSTEM='fbneo',BANANA_ROM=str(fb),TEST_PRIVATE_BF='1',TEST_PRIVATE_PROBE_FAIL='1',result=69)
        self.assertFalse((self.r/'bf').exists());self.assertFalse((self.r/'ra').exists())

    def test_bad_lease_and_unapproved_bf_do_not_run_or_change_saves(self):
        self.run_game(result=69,BANANA_DRM_LEASE_FD='2')
        self.run_game(launcher='run-bananafront',result=69)
        self.assertFalse((self.r/'ra').exists())
        self.assertFalse((self.r/'profile').exists())
        self.assertFalse((self.r/'bf').exists())

    def test_ozone_board_default_clean_app_game_and_existing_preferences(self):
        template=self.r/'etc/banana/retroarch.cfg'
        section=(ROOT/'buildroot/board/duolite/retroarch-menu-default.sh')
        baseline=template.read_text()
        self.assertIn('menu_driver = "rgui"',baseline)
        subprocess.run(['sh',str(section),str(self.r)],check=True)
        expected=baseline.replace('menu_driver = "rgui"','menu_driver = "ozone"')
        self.assertEqual(template.read_text(),expected)
        subprocess.run(['sh',str(section),str(self.r)],check=True)
        self.assertEqual(template.read_text(),expected)
        cfg=self.r/'data/retroarch/retroarch.cfg'
        for args in (['--menu'],['fceumm',str(self.rom)]):
            cfg.unlink()
            self.put('data/banana/settings.conf','ra_frontend = retroarch\n')
            self.run_game(args=args)
            self.assertIn('menu_driver = "ozone"',cfg.read_text().splitlines())
            ra_args=self.contents('ra').splitlines()
            self.assertEqual(ra_args[ra_args.index('--config')+1],str(cfg))
            self.assertNotIn('menu_driver = ',self.contents('ra-append'))
            for preference in ('rgui','ozone','explicit-user-token'):
                cfg.write_text(baseline.replace('menu_driver = "rgui"',f'menu_driver = "{preference}"'))
                self.run_game(args=args)
                self.assertIn(f'menu_driver = "{preference}"',cfg.read_text().splitlines())
                self.assertNotIn('menu_driver = ',self.contents('ra-append'))
        self.put('etc/banana/board','rgds-plus\n')
        template.write_text(baseline)
        self.assertNotEqual(subprocess.run(['sh',str(section),str(self.r)]).returncode,0)
        self.assertEqual(template.read_text(),baseline)
        self.assertIn('menu_driver = "rgui"', (ETC/'retroarch.cfg').read_text())

    def test_retroarch_app_has_no_game_host_or_game_options(self):
        self.run_game(args=['--menu'])
        self.assertIn('--menu',self.contents('ra'))
        self.assertNotIn('-L',self.contents('ra').splitlines())
        self.assertEqual(self.contents('ra-menu-host'),'\n')
        self.assertNotIn('input_menu_toggle = "nul"',self.contents('ra-append'))
        self.assertNotIn('config_save_on_exit = "false"',self.contents('ra-append'))
        self.assertFalse((self.r/'profile').exists())
        self.assertEqual(self.contents('one-panel'),'top\n')

    def test_swanstation_direct_entry_refuses_unqualified_and_foreign_before_configuration(self):
        rom=self.r/'data/roms/psx/sample.cue'
        rom.parent.mkdir();rom.write_bytes(b'fixture only')
        self.put('cores/swanstation_libretro.so','fixture core')
        self.put('data/banana/settings.conf','ra_frontend = retroarch\ncore.psx = swanstation\n')
        cfg=self.r/'data/retroarch/retroarch.cfg'
        old=cfg.read_bytes()
        for system in ('','psx','nes'):
            self.run_game(args=['swanstation',str(rom)],BANANA_SYSTEM=system,BANANA_ROM=str(rom),result=69)
            self.assertFalse((self.r/'ra').exists())
            self.assertEqual(cfg.read_bytes(),old)
        self.put('etc/banana/swanstation-qualified','631f0fb31b809e0f889d7c551fe695788e39c1d3\n')
        self.run_game(args=['swanstation',str(rom)],BANANA_SYSTEM='',BANANA_ROM=str(rom),result=69)
        (self.r/'cores/swanstation_libretro.so').unlink()
        self.put('data/retroarch/cores/swanstation_libretro.so','foreign core')
        self.run_game(args=['swanstation',str(rom)],BANANA_SYSTEM='psx',BANANA_ROM=str(rom),result=69)
        self.assertFalse((self.r/'ra').exists())
        self.assertEqual(cfg.read_bytes(),old)

    def test_swanstation_admitted_uses_existing_ra_owner_and_raw_state_scope(self):
        rom=self.r/'data/roms/psx/sample.cue'
        rom.parent.mkdir();rom.write_bytes(b'fixture only')
        self.put('cores/swanstation_libretro.so','fixture core')
        self.put('data/banana/settings.conf','ra_frontend = bananafront\ncore.psx = swanstation\n')
        self.put('etc/banana/swanstation-qualified','631f0fb31b809e0f889d7c551fe695788e39c1d3\n')
        self.put('bin/banana-perf','#!/bin/sh\nexit 0\n')
        self.put('lib/swanstation-config.py',self.localize((LIB/'swanstation-config.py').read_text()))
        schema=self.r/'usr/share/banana/swanstation-options.tsv'
        schema.write_bytes((ROOT/'system/rootfs/usr/share/banana/swanstation-options.tsv').read_bytes())
        subprocess.run(['python3',str(ROOT/'buildroot/board/duolite/swanstation-software-schema.py'),str(schema)],check=True)
        self.run_game(args=['swanstation',str(rom)],BANANA_SYSTEM='psx',BANANA_ROM=str(rom),BANANA_DRM_LEASE_FD='',result=69)
        self.assertFalse((self.r/'ra').exists())
        self.run_game(args=['swanstation',str(rom)],BANANA_SYSTEM='psx',BANANA_ROM=str(rom))
        self.assertFalse((self.r/'bf').exists())
        self.assertIn(str(self.r/'cores/swanstation_libretro.so'),self.contents('ra'))
        self.assertIn(f'savefile_directory = "{self.r}/data/saves/psx"',self.contents('ra-append'))
        self.assertIn(f'savestate_directory = "{self.r}/data/states/psx/swanstation"',self.contents('ra-append'))
        self.assertIn('swanstation_GPU_Renderer = "Software"',self.contents('data/retroarch/config/SwanStation/SwanStation.opt'))

    def test_kairo_requires_owner_scope_and_no_state_commands(self):
        rom=self.r/'data/roms/pc98/sample.hdm';rom.parent.mkdir();rom.write_bytes(b'fixture disk')
        self.put('cores/kairo98_libretro.so','fixture core')
        self.put('cores/np2kai_libretro.so','wrong core')
        self.put('data/banana/settings.conf','ra_frontend = bananafront\ncore.pc98 = kairo98\nra_btn_r2.pc98 = save\nra_btn_l2.pc98 = load\n')
        self.run_game(args=['kairo98',str(rom)],BANANA_SYSTEM='pc98',BANANA_ROM=str(rom),result=69)
        self.put('etc/banana/kairo98-qualified','kairo98-lite-storage-guard-v1\n')
        self.run_game(args=['kairo98',str(rom)],BANANA_SYSTEM='',BANANA_ROM=str(rom),result=69)
        self.run_game(args=['kairo98',str(rom)],BANANA_SYSTEM='pc98',BANANA_ROM=str(rom),result=69)
        self.run_game(args=['kairo98',str(rom)],BANANA_SYSTEM='pc98',BANANA_ROM=str(rom),
                      BANANA_DUOLITE_KAIRO98_LOWER_READY='1',BANANA_DRM_LEASE_FD='',result=69)
        self.assertFalse((self.r/'ra').exists())
        self.run_game(args=['kairo98',str(rom)],BANANA_SYSTEM='pc98',BANANA_ROM=str(rom),BANANA_DUOLITE_KAIRO98_LOWER_READY='1')
        self.assertFalse((self.r/'bf').exists())
        self.assertIn(str(self.r/'cores/kairo98_libretro.so'),self.contents('ra'))
        opts=self.contents('ra-append')
        for k in ('savestate_auto_save','savestate_auto_load'):
            self.assertEqual([x for x in opts.splitlines() if x.startswith(k+' = ')][-1],k+' = "false"')
        for hk in ('save_state','load_state','state_slot_increase','state_slot_decrease'):
            for suffix in ('','_btn','_axis'):
                self.assertIn(f'input_{hk}{suffix} = "nul"',opts)
        self.assertIn(f'savefile_directory = "{self.r}/data/saves"',opts)
        self.assertFalse((self.r/'data/states/pc98').exists())
        if (self.r/'run/banana/ra-buttons').exists():
            self.assertNotIn('SAVE_STATE',self.contents('run/banana/ra-buttons'))
            self.assertNotIn('LOAD_STATE',self.contents('run/banana/ra-buttons'))

    def test_ps1_real_retroarch_guard_uses_effective_core_after_button_commands(self):
        rom=self.r/'data/roms/psx/sample.cue'
        rom.parent.mkdir();rom.write_bytes(b'fixture only')
        self.put('cores/pcsx_rearmed_libretro.so','fixture core')
        self.put('data/banana/settings.conf','ra_frontend = retroarch\ncore.psx = pcsx_rearmed\nra_btn_r2.psx = ff\n')
        self.run_game(args=['pcsx_rearmed',str(rom)],BANANA_SYSTEM='psx',BANANA_ROM=str(rom))
        append=self.contents('ra-append')
        self.assertIn(f'savefile_directory = "{self.r}/data/saves/psx"',append)
        self.assertIn(f'savestate_directory = "{self.r}/data/states/psx/pcsx_rearmed"',append)
        self.assertFalse((self.r/'data/saves/psx/sample.srm').exists())
    def test_new_lite_raw_default_and_frontend_private_states(self):
        self.put('data/banana/settings.conf','ra_frontend = bananafront\ncore.nes = banananes\n')
        self.run_game()
        args=self.contents('bf').splitlines()
        saves=self.r/'data/saves/nes'
        bfstate=self.r/'data/states/nes/banananes/bananafront'
        self.assertEqual(args[args.index('--save-dir')+1],str(saves))
        self.assertEqual(args[args.index('--states')+1],str(bfstate))
        raw=saves/'local.srm';raw.write_bytes(b'front fixture')
        self.put('data/banana/settings.conf','ra_frontend = retroarch\ncore.nes = fceumm\n')
        self.run_game()
        append=self.contents('ra-append')
        self.assertIn(f'savefile_directory = "{saves}"',append)
        self.assertIn(f'savestate_directory = "{self.r}/data/states/nes/fceumm/retroarch"',append)
        self.assertEqual(raw.read_bytes(),b'front fixture')
        self.assertEqual((self.r/'data/retroarch/retroarch.cfg').read_text().count(
            f'savefile_directory = "{self.r}/data/saves"'),1)

    def test_non_duo_no_adapter_or_probe(self):
        self.put('etc/banana/board','rgds-plus\n')
        self.put('data/banana/settings.conf','ra_frontend = retroarch\n')
        self.run_game(BANANA_DRM_LEASE_FD='')
        self.assertNotIn('video_rotation = "1"',self.contents('ra-append'))
        self.assertEqual(self.contents('ra-menu-host'),'\n')
        self.assertEqual(self.contents('ra-osd-portrait'),'\n')
        self.assertFalse((self.r/'probe').exists())

if __name__=='__main__':
    unittest.main()


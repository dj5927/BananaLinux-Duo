"""Replay the packaged wrapper with isolated storage and a recording child."""
import os, subprocess, sys, tempfile, shutil
from pathlib import Path
root=Path(sys.argv[1]).resolve()
lib=root/'usr/libexec/banana'
with tempfile.TemporaryDirectory() as tmp:
    t=Path(tmp)
    for name in ('emulator-defaults','sa-settings-scummvm.py','sa_controller_profiles.py','psp_native_profile.py'):
        shutil.copy2(lib/name,t/name)
    launcher=t/'run-scummvm'
    script=(lib/launcher.name).read_text()
    probe='/usr/bin/python3 -I -B -S /usr/libexec/banana/sm7750/shared-owner-runtime.py'
    assert script.count(probe)==1
    script=script.replace(probe,'echo "$TEST_MODEL"').replace('/run/banana',tmp+'/run')
    script=script.replace('/data/roms/',tmp+'/data/roms/').replace('DATA:-/data}', 'DATA:-'+tmp+'/data}')
    launcher.write_text(script.replace('/usr/bin/scummvm',tmp+'/child'))
    child=t/'child'
    child.write_text("""#!/bin/sh
set -eu
test "$BANANA_SCUMM_TOUCH_PANEL" = 1
test "$SDL_BANANA_PANELS" = top
test "$SDL_BANANA_TOP" = DSI-1
test "$SDL_VIDEODRIVER" = offscreen
test "$LD_LIBRARY_PATH" = /usr/lib/banana/sm7750-saturn-test
printf '%s\\n' "$@" >> "$TEST_OUT"
if [ ! -e "$TEST_ONCE" ]; then touch "$TEST_ONCE" "$BANANA_SCUMM_RESTART"; fi
""")
    child.chmod(0o755)
    out=t/'args'
    fifo=t/'run/retroarch.cmd'
    fifo.parent.mkdir()
    os.mkfifo(fifo)
    entry=t/'data/roms/scummvm/한글 폴더/게임.scummvm'
    entry.parent.mkdir(parents=True)
    entry.write_text('scumm:monkey\r\n')
    cfg=t/'data/banana'
    cfg.mkdir()
    (cfg/'emulator-defaults.conf').write_text('scummvm.aspect = on\nscummvm.filtering = off\nscummvm.subtitles = on\n')
    with open('/dev/null') as mock:
        for model in ('retroid-duo','retroid-duo-lite-plus'):
            env=dict(PATH='/usr/bin:/bin',TEST_MODEL=model,TEST_OUT=str(out),TEST_ONCE=str(t/'once'),
                     BANANA_BOARD=model,BANANA_SM7750_SA_TOP_LEASE=model,BANANA_SYSTEM='scummvm',
                     BANANA_TOP='DSI-1',BANANA_BOTTOM='DSI-2',BANANA_TOP_ROTATION='270',
                     BANANA_SCUMM_OWNER_TEST_SESSION='sm7750-scummvm-owner-test-v1',
                     BANANA_DRM_LEASE_FD=str(mock.fileno()),BANANA_RA_CMD=str(fifo))
            def run(code,**overrides):
                proc=subprocess.run(['sh',launcher,entry],env={**env,**overrides},timeout=8,
                                    pass_fds=(mock.fileno(),),capture_output=True)
                assert proc.returncode==code,(proc,overrides)
            for k in env:
                if k.startswith('BANANA_'): run(69,**{k:'invalid'})
            assert not out.exists()
            run(0)
            args=out.read_text().splitlines()
            for item in ('scumm:monkey','--aspect-ratio','--no-filtering','--subtitles','--path='+str(entry.parent)):
                assert args.count(item)==2,(item,args,(cfg/'logs/scummvm.log').read_text())
            out.unlink()
            (t/'once').unlink()
            entry.write_text('--help')
            run(2)
            assert not out.exists()
            entry.write_text('scumm:monkey\r\n')
            assert list(fifo.parent.iterdir())==[fifo]
            print('PASS',model,'session fields, descriptor, flags, one restart and cleanup')

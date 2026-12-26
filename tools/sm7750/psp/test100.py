"""Host supervisor + real FIFO/socket + ARM channel probe. No display or ROM."""
import os
from pathlib import Path
import shutil
import sys
import tempfile
from unittest.mock import patch

out = Path(sys.argv[1]).resolve()
probe = Path(sys.argv[2]).resolve()
sys.path.insert(0,str(out/'usr/libexec/banana/sm7750/psp'))
import supervisor as s
import channel99
import lite_status

root = out/'usr/lib/banana/sm7750-psp-test'
verify = s.verify_components
launch = channel99.launch
qemu = shutil.which('qemu-aarch64')
assert qemu and probe.is_file()
s.MARKER = out/'etc/banana/sm7750-psp-owner-test'
s.R = root
s.ENGINE = root/'ppsspp/PPSSPPSDL'
s.verify_components = lambda: verify(root)


def substitute(argv, env, work, log, fd):
    assert argv[0] == str(s.ENGINE) and argv[-1] == str(rom)
    assert env['SDL_AUDIO_DRIVER'] == 'dummy'
    assert Path(env['SDL_GAMECONTROLLERCONFIG_FILE']).is_file()
    assert env['BANANA_BOARD'] == board
    (work/'ready').touch()
    return launch([qemu,str(probe)],env,work,log,fd)


def status(detail, caps='quit'):
    reports.append((detail,caps))
    if caps == 'quit,menu':
        with s.FIFO.open('wb') as f:
            f.write(b'MENU_TOGGLE\n')
    return True


for board in ('retroid-duo','retroid-duo-lite-plus'):
    with tempfile.TemporaryDirectory() as tmp, open(os.devnull,'rb') as lease:
        s.RUNTIME = s.DATA = Path(tmp).resolve()
        rom = s.DATA/'roms/psp/test.iso'
        rom.parent.mkdir(parents=True)
        rom.touch()
        s.FIFO = s.RUNTIME/'retroarch.cmd'
        os.mkfifo(s.FIFO)
        reports = []
        env = dict(BANANA_BOARD=board,BANANA_SYSTEM='psp',BANANA_SM7750_SA_TOP_LEASE=board,
                   BANANA_TOP='DSI-1',BANANA_BOTTOM='DSI-2',BANANA_TOP_ROTATION='270',
                   BANANA_RA_CMD=str(s.FIFO),BANANA_DRM_LEASE_FD=str(lease.fileno()),
                   BANANA_SA_PAUSE_FILE=f'/run/banana/rpg-pause-{os.getpid()}',
                   BANANA_EASY_STATUS_FILE=f'/run/banana/mkxp-status-{os.getpid()}',
                   ALSA_CONFIG_PATH='/usr/share/banana/sm7750/muted-alsa.conf')
        with patch.dict(os.environ,env,clear=True), patch.object(sys,'argv',['test',str(rom)]), \
             patch.object(s.subprocess,'check_output',return_value=board), \
             patch.object(channel99,'launch',substitute), patch.object(lite_status,'report',status):
            assert s.main() == 0
            assert reports[:2] == [('PPSSPP','quit'),('PPSSPP','quit,menu')]
            os.environ['BANANA_BOTTOM']='DP-1'
            try:
                s.main()
            except ValueError as exc:
                assert 'panel' in str(exc)
            else:
                raise AssertionError('accepted Lite session')
        print(board,'PASS',reports)

# Optional negative test with the real executable and shared image libraries.
if len(sys.argv) == 4:
    image = Path(sys.argv[3])
    assert (image/'lib/ld-linux-aarch64.so.1').is_file()
    def engine(argv, env, work, log, fd):
        libs = f"{root}:{image}/usr/lib:{image}/lib"
        return launch([qemu,'-L',str(image),'-E','LD_LIBRARY_PATH='+libs,
                       '-E','LD_BIND_NOW=1',*argv],env,work,log,fd)

    with tempfile.TemporaryDirectory() as tmp, open(os.devnull,'rb') as lease:
        s.RUNTIME = s.DATA = Path(tmp).resolve()
        rom = s.DATA/'roms/psp/test.iso'
        rom.parent.mkdir(parents=True)
        rom.touch()
        s.FIFO = s.RUNTIME/'retroarch.cmd'
        os.mkfifo(s.FIFO)
        env['BANANA_RA_CMD'] = str(s.FIFO)
        env['BANANA_DRM_LEASE_FD'] = str(lease.fileno())
        with patch.dict(os.environ,env,clear=True), patch.object(sys,'argv',['test',str(rom)]), \
             patch.object(s.subprocess,'check_output',return_value=board), \
             patch.object(channel99,'launch',engine):
            try:
                s.main()
            except RuntimeError as exc:
                assert 'did not enter game state' in str(exc)
            else:
                raise AssertionError('invalid lease accepted')
        log = (s.DATA/'banana/logs/owner-ppsspp.log').read_text(errors='replace')
        print(log[-900:])
        assert 'invalid or non-upper DRM lease' in log and 'ready=False' in log

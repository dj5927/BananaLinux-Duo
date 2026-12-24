#!/usr/bin/env python3
"""Run the production session script against an isolated fake filesystem."""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
RCS = ROOT / 'buildroot/board/duolite/rootfs/etc/init.d/rcS'
SESSION = ROOT / 'system/rootfs/usr/bin/banana-ui-session'
# Run only the rcS pre-device prefix: never invoke mount or disk setup.
rc = RCS.read_text()
boundary = '# A clean owner component'
assert rc.count(boundary) == 1
prefix = rc.split(boundary)[0]
env = {'PATH': '/usr/bin:/bin', 'LC_TIME': 'C'}
show = 'printf "%s|%s|%s|%s\\n" "$LANG" "$LC_CTYPE" "${LC_ALL-unset}" "$LC_TIME"'
assert subprocess.check_output(['sh', '-c', prefix + '\nsh -c ' + repr(show)],
                               env=env, text=True).strip() == 'C.UTF-8|C.UTF-8|unset|C'
with tempfile.TemporaryDirectory(prefix='banana-session-locale-') as folder:
    root = Path(folder)
    for directory in ('etc/banana', 'proc', 'data/banana/logs', 'run/banana',
                      'usr/libexec/banana', 'usr/bin'):
        (root / directory).mkdir(parents=True)
    (root / 'proc/cmdline').write_text('')
    board = root / 'etc/banana/board'
    hardware = root / 'etc/banana/hardware.env'
    hardware.write_text('export BANANA_TOP=DSI-1\n')
    # Rebase literal absolute paths only. The actual session control flow,
    # cat/merge/log/exec and child-shell inheritance are unchanged.
    script = SESSION.read_text()
    for path in ('/etc/banana/', '/data/', '/run/banana/', '/proc/cmdline',
                 '/usr/libexec/banana/', '/usr/bin/banana-ui'):
        script = script.replace(path, folder + path)
    script_path = root / 'session.sh'
    script_path.write_text(script)
    merge = root / 'usr/libexec/banana/systems-merge'
    merge.write_text('#!/bin/sh\n' + show + ' >&2\n')
    merge.chmod(0o755)
    ui = root / 'usr/bin/banana-ui'
    # Equivalent of UI fork/exec of the game shell, as used by launchers.
    ui.write_text('#!/bin/sh\nsh -c ' + repr(show) + '\n')
    ui.chmod(0o755)
    for model, hardware_present, inherited, expected in (
        ('duolite', True, {}, 'C.UTF-8|C.UTF-8|unset|C'),
        ('duolite', False, {}, 'C.UTF-8|C.UTF-8|unset|C'),
        ('duolite', True, {'LANG': 'C', 'LC_CTYPE': 'C'}, 'C.UTF-8|C.UTF-8|unset|C'),
        ('rgds', True, {'LANG': 'C', 'LC_CTYPE': 'C'}, 'C|C|unset|C'),
        ('retroid-pocket-duo', True, {'LANG': 'C', 'LC_CTYPE': 'C'}, 'C|C|unset|C'),
    ):
        board.write_text(model + '\n')
        if hardware_present:
            hardware.write_text('export BANANA_TOP=DSI-1\n')
        else:
            hardware.unlink(missing_ok=True)
        subprocess.run(['sh', str(script_path)], env={**env, **inherited}, check=True)
        observed = (root / 'data/banana/logs/banana-ui.log').read_text().splitlines()
        assert observed == [expected, expected], (model, observed)
    print('PASS Lite rcS child, independently respawned UI/merge/guest UTF-8; RG DS and non-Lite unchanged')

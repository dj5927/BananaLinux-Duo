"""Exercise the packed Pirry exit report without a ROM, BIOS, DRM lease or session."""
import hashlib
import json
from pathlib import Path
import runpy
import sys
import tempfile

root=Path(sys.argv[1]).resolve(strict=True)
if root==Path('/'):
    raise ValueError('expected mounted test root')
lib=root/'usr/lib/banana'
tools=root/'usr/libexec/banana'
lite=(root/'etc/banana/board').read_text().strip()=='duolite'
if lite:
    supervisor=tools/'pirry-owner-test-supervisor.py'
    engine=lib/'owner-saturn-test/yabasanshiro'
    shell=(tools/'run-pirry-owner-test').read_text()
    assert hashlib.sha256(supervisor.read_bytes()).hexdigest() in shell
    assert (root/'etc/banana/version').read_text().strip()=='0.8.0.113-beta7'
else:
    supervisor=tools/'sm7750/pirry/supervisor.py'
    engine=lib/'sm7750-saturn-test/yabasanshiro'
    assert (tools/'sm7750/audio111/report.py').is_file()
sdl=(engine.parent/'libSDL2-2.0.so.0').read_bytes()
assert (b'duo-frame n=%u span_ms=%.2f presented_fps=%.2f read_ms=%.3f '
        b'rotate_hud_ms=%.3f flip_ms=%.3f') in sdl
binary=engine.read_bytes()
assert hashlib.sha256(binary).hexdigest() in supervisor.read_text()
for name in (b'pause',b'resume'):
    assert b'duo-frame-break '+name+b'\n\0' in binary
replay=runpy.run_path(str(supervisor))['replay_runtime_diagnostics']
fast=b'duo-frame n=120 span_ms=2000.00 presented_fps=60.00 read_ms=2.000 rotate_hud_ms=1.000 flip_ms=5.000'
slow=b'duo-frame n=15 span_ms=3000.00 presented_fps=5.00 read_ms=8.123 rotate_hud_ms=4.001 flip_ms=14.125'
pause=b'duo-frame-break pause'
resume=b'duo-frame-break resume'

def report(*rows):
    body=b'private filename\n'+b'\n'.join(rows)+b'\n'
    with tempfile.TemporaryFile('w+b',buffering=0) as log:
        log.write(body)
        replay(log)
        log.seek(0)
        assert log.read(len(body))==body
        extra=log.read()
        assert extra.startswith(b'\nPirry timing: ') and b'private' not in extra
        return json.loads(extra.split(b': ',1)[1])

assert report(fast,pause,resume,slow,fast)==dict(
    windows=2,excluded_menu_windows=1,frames=240,window_fps=60.0,
    read_ms=2.0,rotate_hud_ms=1.0,flip_ms=5.0)
assert report(slow,slow)==dict(windows=2,frames=30,window_fps=5.0,
    read_ms=8.123,rotate_hud_ms=4.001,flip_ms=14.125)
assert report(pause,resume,slow)==dict(windows=0,excluded_menu_windows=1)
assert report(fast,b'x'*67000,slow)['window_fps']==5.0
assert report(b'bad',slow+b' private')=={'windows':0}
print('PASS',supervisor.name,'engine pin, menu break, sustained slow, bounded tail and invalid rows')

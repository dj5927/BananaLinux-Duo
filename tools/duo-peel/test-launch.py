"""Trace the real Alpha 04 shell adapter using only temporary files and a fake display process."""
from pathlib import Path
import json
import runpy
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

here = Path(__file__).resolve().parent
bridge = runpy.run_path(str(here/'peel-3ds'))
settings = runpy.run_path(str(here.parents[1]/'system/rootfs/usr/libexec/banana/sa-settings-lizahar.py'))
src = Path(sys.argv[1]).resolve()/'standalone'
with tempfile.TemporaryDirectory() as tmp:
    app = Path(tmp)
    data = app/'data'
    (data/'banana').mkdir(parents=True)
    (app/'run').mkdir()
    (app/'VERSION').write_text('0.3.1-duolite.4\n')
    runtime = app/'runtime'
    runtime.mkdir()
    (runtime/'duolite').write_text('duolite\n')
    rom = data/'roms/3ds/자료/테스트.3dsx'
    rom.parent.mkdir(parents=True)
    rom.touch()
    for f in ['library','play.sh','runtime/azahar_libretro.so','runtime/azahar_vulkan_libretro.so']:
        (app/f).touch()
    script = (src/'run-peel').read_text()
    for name in ('/data/', '/run/', '/sys/'):
        script = script.replace(name, tmp+name)
    (app/'run-peel').write_text(script)
    original = (src/'runtime/core-options.cfg').read_bytes()
    (runtime/'core-options.cfg').write_bytes(original)
    stub = runtime/'peel'
    stub.write_text("""#!/bin/sh
set -eu
test "$BANANA_TOP:$BANANA_BOTTOM:$BANANA_TOP_ROTATION" = DSI-1:DP-1:270
test "$BANANA_TOUCH:$BANANA_TOUCH_TOP" = 4c80000.i2c:4a88000.i2c
test "$PEEL_FILTER_SCREEN:$PEEL_SCREEN_FILTER" = bottom:rgb
test "$2" = "$PWD/data/roms/3ds/자료/테스트.3dsx"
echo "${1##*/}" >> calls
if [ -n "${PEEL_RENDERER_MARK:-}" ]; then unlink "$PEEL_RENDERER_MARK"; fi
""")
    stub.chmod(0o755)
    run, launch = settings['run'], bridge['launch']
    with patch.dict(run.__globals__, lite_peel=lambda: True), \
         patch.dict(launch.__globals__, APP=app, DATA=data/'peel-duolite'), \
         patch.object(runpy, 'run_path', return_value=settings):
        for api in ('opengl', 'vulkan'):
            values = dict(peel_renderer=api, peel_filter_screen='bottom', peel_screen_filter='rgb')
            args = SimpleNamespace(data=str(data/'banana'),game=str(rom),action='batch',
                                   edits=json.dumps({'values':values}))
            assert run(args, False)['ok']
            assert launch(rom) == 0
    assert (app/'calls').read_text().splitlines() == ['azahar_libretro.so','azahar_vulkan_libretro.so']
    assert (runtime/'core-options.cfg').read_bytes() == original
    print('PASS Korean path, per-game GLES and Vulkan, lower RGB filter, immutable defaults')

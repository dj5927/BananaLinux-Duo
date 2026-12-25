"""Exercise the actual launcher parser, profile priority and model-specific sizes."""
import os
from pathlib import Path
import runpy
import sys
import tempfile

base = Path(sys.argv[1]).resolve()
scripts = base/'usr/libexec/banana'
sys.path.insert(0, str(scripts))
from lite_profile import choices

launch = runpy.run_path(str(scripts/'run-owner-armsx2'))
size = launch['output_geometry']
assert size({}) == ('640x360', 921664)
key = 'ps2/Fixture.iso'
with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    (d/'emulator-defaults.conf').write_text('ps2.ps2_output = 960x540\n')
    assert size(choices(d, key, 'ps2')) == ('640x360', 921664)
    for v in ('960x540', '640x360', 'auto', '1080p', '960x541', '-1', '4K'):
        (d/'rpg-per-game.conf').write_text(key.encode().hex()+'.ps2_output = '+v+'\n')
        expect = ('960x540', 2073664) if v == '960x540' else ('640x360', 921664)
        assert size(choices(d, key, 'ps2')) == expect
        assert size(choices(d, 'ps2/Other.iso', 'ps2')) == ('640x360', 921664)
        assert 'ps2_output' not in choices(d, key, 'psp')
for name in ('armsx2-sdl', 'armsx2-presenter'):
    data = (base/'usr/lib/banana/owner-gpu-test/armsx2'/name).read_bytes()
    assert all(token in data for token in (b'BANANA_OWNER_ARMSX2_OUTPUT', b'640x360', b'960x540'))
print('PASS two frame sizes, defaults, invalid input, independent titles and engines')

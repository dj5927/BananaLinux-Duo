"""Exercise the packaged supervisor's profile merge without starting a game."""
import itertools
import os
from pathlib import Path
import runpy
import sys
import tempfile
import textwrap

root = Path(sys.argv[1]).resolve()
lib = root / 'usr/libexec/banana/sm7750/ps2'
sys.path.insert(0, str(lib))
from armsx2_owner_profile import launch_env

source = (lib / 'supervisor.py').read_text()
start = source.index('    from lite_profile import choices\n')
end = source.index('    frame=os.memfd_create', start)
merge = compile(textwrap.dedent(source[start:end]), 'supervisor-profile', 'exec')
geometry = runpy.run_path(str(lib / 'supervisor.py'))['output_geometry']
assert source.index('ee.update(profile)', end) < source.index('env=ee', end)
fields = {
    'ps2_resolution': ('RESOLUTION', ('auto','1','1.5','2')),
    'ee_cycle_rate': ('EE_RATE', ('auto','0','-1','-2')),
    'ee_cycle_skip': ('EE_SKIP', ('auto','0','1')),
    'turbo_speed': ('TURBO', ('auto','1.5','2')),
}

def check(game, expected, width):
    os.environ['BANANA_GAME_KEY'] = 'ps2/' + game
    env = dict(os=os, DATA=data, rom=shelf/game, launch_env=launch_env, output_geometry=geometry)
    exec(merge, env)
    assert env['profile']['BANANA_OWNER_ARMSX2_PROFILE_V1'] == '1'
    for k, v in expected.items():
        assert env['profile']['BANANA_OWNER_ARMSX2_'+fields[k][0]] == v, (k, v, env['profile'])
    height = width * 9 // 16
    assert env['output'] == f'{width}x{height}' and env['N'] == 64+width*height*4

with tempfile.TemporaryDirectory() as tmp:
    data = Path(tmp)
    settings = data / 'banana'
    settings.mkdir()
    shelf = data / 'roms/ps2'
    shelf.mkdir(parents=True)
    one, two = '한글 게임.iso', '다른 게임.chd'
    for game in (one, two):
        (shelf/game).touch()
    prefix = ('ps2/'+one).encode().hex()+'.'
    overrides = {'ps2_resolution':'1.5', 'ee_cycle_rate':'auto', 'ps2_output':'960x540'}
    (settings/'rpg-per-game.conf').write_text(''.join(prefix+k+' = '+v+'\n' for k,v in overrides.items()))
    for count, values in enumerate(itertools.product(*(v[1] for v in fields.values())), 1):
        defaults = dict(zip(fields, values))
        (settings/'emulator-defaults.conf').write_text(''.join('ps2.'+k+' = '+v+'\n' for k,v in defaults.items()))
        check(one, dict(defaults, ps2_resolution='1.5', ee_cycle_rate='auto'), 960)
        check(two, defaults, 640)
    assert count == 144
    print('PASS 288 profile merges, Korean game keys, two output buffer sizes')

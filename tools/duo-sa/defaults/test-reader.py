"""Check saved X-menu values against the Lite runtime adapters."""
from pathlib import Path
import sys
import tempfile
import configparser

sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'usr/libexec/banana'))
from lite_profile import choices, psp_config, flycast_config
from sa_controller_profiles import resolved

source = Path(sys.argv[2]).read_bytes()
with tempfile.TemporaryDirectory() as td:
    data = Path(td)
    (data / 'emulator-defaults.conf').write_bytes(source)
    psp = choices(data, 'psp/Sample.iso', 'psp')
    dc = choices(data, 'dreamcast/Sample.chd', 'dreamcast')
    sat = resolved(data, 'saturn', 'saturn/Sample.chd')
    ps2 = choices(data, 'ps2/Sample.iso', 'ps2')
    assert psp == dict(resolution='2', frameskip='1', vsync='on', sound='on'), psp
    assert dc == dict(resolution='2', frameskip='1', vsync='on', fps='on'), dc
    assert {k: sat[k] for k in ('resolution','frameskip','compute','interlace')} == dict(
        resolution='2', frameskip='on', compute='off', interlace='on'), sat
    assert ps2 == dict(ps2_resolution='1.5', ee_cycle_rate='-1',
                       ee_cycle_skip='1', turbo_speed='2'), ps2
    assert flycast_config(dc) == 'config:rend.Resolution=960,config:ta.skip=1,config:rend.vsync=yes,config:rend.ShowFPS=yes'
    [arg] = psp_config(data, data, psp)
    c = configparser.RawConfigParser()
    c.read(arg.split('=', 1)[1])
    assert c.getint('Graphics','InternalResolution') == 2
    assert c.getint('Graphics','FrameSkip') == 1
    assert c.getboolean('Graphics','VerticalSync') and c.getboolean('Sound','Enable')
    print('PASS PSP INI, Dreamcast arguments, Saturn and PS2 values')

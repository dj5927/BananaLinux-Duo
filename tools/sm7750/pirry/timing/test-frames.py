from frames import summary

first=b'duo-frame n=120 span_ms=2000.00 presented_fps=60.00 read_ms=2.00 rotate_hud_ms=1.00 flip_ms=5.00'
second=b'duo-frame n=15 span_ms=3000.00 presented_fps=5.00 read_ms=8.00 rotate_hud_ms=4.00 flip_ms=14.00'
assert summary(first+b' private')=={'windows':0}
assert summary(first.replace(b'60.00',b'99.00'))=={'windows':0}
assert summary(first.replace(b'5.00',b'55.00'))=={'windows':0}
assert summary(b'other line\n'+first+b'\n'+second)==dict(
    windows=2,frames=135,window_fps=27.0,read_ms=2.667,rotate_hud_ms=1.333,flip_ms=6.0)
print('PASS weighted timings, rejected private and invalid rows')

from frames import collect
from pathlib import Path
import tempfile

current = (b'duo-frame n=15 span_ms=3000.00 presented_fps=5.00 '
           b'read_ms=8.123 rotate_hud_ms=4.001 flip_ms=14.125')
expected = dict(windows=1,frames=15,window_fps=5.0,read_ms=8.123,
                rotate_hud_ms=4.001,flip_ms=14.125)
assert summary(current)==expected
for invalid in (current+b'1', current.replace(b'5.00 ',b'5.000 '),
                current.replace(b'8.123',b'8.1'), current+b' /data/roms/private'):
    assert summary(invalid)=={'windows':0}
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'log'
    path.write_bytes(b'x'*70000+b'\n'+current+b'\n')
    assert collect(path)==expected
    path.write_bytes(b'x'+current+b'\n'+b' '*(65535-len(current)))
    assert collect(path)=={'windows':0}
print('PASS three-decimal SDL phases and bounded log tail')

pause = b'duo-frame-break pause'
resume = b'duo-frame-break resume'
def trace(*events):
    return summary(b'\n'.join(events))

assert trace(pause, resume, second)==dict(windows=0,excluded_menu_windows=1)
assert trace(first, pause, resume, second, first)==dict(
    windows=2,frames=240,window_fps=60.0,read_ms=2.0,rotate_hud_ms=1.0,
    flip_ms=5.0,excluded_menu_windows=1)
assert trace(resume,second,current)==dict(expected,excluded_menu_windows=1)
assert trace(pause,first,resume,second,current)==dict(expected,excluded_menu_windows=2)
assert trace(pause,resume,pause,resume,second,current)==dict(expected,excluded_menu_windows=1)
assert trace(resume+b' extra',current)==expected
assert trace(second,current)['window_fps']==5.0
print('PASS lower-menu crossover excluded, consecutive 5 fps samples retained')

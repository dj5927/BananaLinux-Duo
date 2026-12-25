from frames import summary

first=b'duo-frame n=120 span_ms=2000.00 presented_fps=60.00 read_ms=2.00 rotate_hud_ms=1.00 flip_ms=5.00'
second=b'duo-frame n=15 span_ms=3000.00 presented_fps=5.00 read_ms=8.00 rotate_hud_ms=4.00 flip_ms=14.00'
assert summary(first+b' private')=={'windows':0}
assert summary(first.replace(b'60.00',b'99.00'))=={'windows':0}
assert summary(first.replace(b'5.00',b'55.00'))=={'windows':0}
assert summary(b'other line\n'+first+b'\n'+second)==dict(
    windows=2,frames=135,window_fps=27.0,read_ms=2.667,rotate_hud_ms=1.333,flip_ms=6.0)
print('PASS weighted timings, rejected private and invalid rows')

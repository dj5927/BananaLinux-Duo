import json,subprocess,sys,tempfile
from pathlib import Path
from session import inspect
def make(n):
    return [f'duo-flip submitted={121+120*i} confirmed={121+120*i} intervals=120 drm_fps=60.00 max_ms=16.667 resets=0' for i in range(n)]
stage='duo-frame n=120 span_ms=2000.00 presented_fps=60.00 read_ms=1.000 rotate_hud_ms=2.000 flip_ms=3.000'
assert not inspect(make(29))['complete_60s']
rows=make(30)+[stage]
assert inspect(rows)['complete_60s']
assert inspect(rows)['separate_stage_samples']['mean_per_frame']['rotate_hud_ms']==2
pause=inspect(['duo-frame-break pause',rows[0],'duo-frame-break resume']+rows[1:])
assert pause['menu_windows_skipped']==2 and not pause['complete_60s']
assert 'separate_stage_samples' not in pause
with tempfile.TemporaryDirectory(dir='/dev/shm') as d:
    a=Path(d)/'private-title'
    b=Path(d)/'other'
    a.write_text('private-title\n'+'\n'.join(rows))
    for good in (False,True):
        if good:b.write_text('\n'.join(make(30)))
        cmd=[sys.executable,'-B',str(Path(__file__).with_name('session.py')),str(a),str(b)]
        p=subprocess.run(cmd,capture_output=True,text=True)
        assert p.returncode==int(not good)
        assert 'private-title' not in p.stdout and not p.stderr
        assert json.loads(p.stdout)['dreamcast']['display_seconds']==60
print('PASS 60s threshold, independent samples, missing log, privacy and pause handling')

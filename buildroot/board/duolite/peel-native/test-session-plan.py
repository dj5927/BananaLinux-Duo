#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Host fixture ONLY, never invokes launch, mount or a native binary."""
import runpy, tempfile
from pathlib import Path

p=runpy.run_path(str(Path(__file__).with_name('peel-native-session.py')))
def denied(f,*args):
    try: f(*args)
    except (OSError,ValueError): return
    raise AssertionError('unexpected acceptance')
assert p['model']('duolite\n',b'retroidpocket,duolite\0qcom,sm6125\0')['BANANA_BOTTOM']=='DP-1'
for marker,dt in [('duolite\n',b'retroidpocket,duolite-plus\0retroidpocket,duolite\0'),
                  ('duolite-plus\n',b'retroidpocket,duolite\0qcom,sm6125\0'),
                  ('duolite\n',b'qcom,sm6125\0retroidpocket,duolite\0')]:
    denied(p['model'],marker,dt)
with tempfile.TemporaryDirectory() as tmp:
    data=Path(tmp).resolve()
    a=p['prepare'](data); assert len(a)==2
    assert a==p['prepare'](data)
    (a[0][0]/'user-save').write_text('preserved')
    assert a==p['prepare'](data) and (a[0][0]/'user-save').read_text()=='preserved'
    (a[0][1]/'dont-hide').touch()
    denied(p['prepare'],data);assert (a[0][1]/'dont-hide').exists()
    (a[0][1]/'dont-hide').unlink()
    (data/'peel-duolite/legacy').mkdir()
    denied(p['prepare'],data)
    (data/'peel-duolite/legacy').rmdir()
    a[1][1].rmdir();a[1][1].symlink_to(a[1][0],target_is_directory=True)
    denied(p['prepare'],data)
    denied(p['validate_runtime'],data/'no-app',data/'no-marker')
print('PASS exact Lite first compatible; wrong/reordered SM board denied; stable initial shared dirs; preservation; conflict/legacy/symlink and absent qualification denial')

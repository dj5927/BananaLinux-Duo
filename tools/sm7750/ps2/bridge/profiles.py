"""Replay PS2 settings with the shared root's modules and synthetic empty files."""
from pathlib import Path
import sys,tempfile,runpy
root=Path(sys.argv[1]).resolve()
lib=root/'usr/libexec/banana/sm7750/ps2'
sys.path.insert(0,str(lib))
from armsx2_owner_profile import launch_env,ROWS
from lite_profile import choices
geometry=runpy.run_path(str(lib/'supervisor.py'))['output_geometry']
runs=list(map(Path,sys.argv[2:]))
assert len(runs)==18
expected=dict(ps2_resolution="1",ee_cycle_rate="0",ee_cycle_skip="0",turbo_speed="1.5",ps2_output="960x540")
with tempfile.TemporaryDirectory() as d:
    data=Path(d)/'banana'
    data.mkdir()
    shelf=Path(d)/'roms/ps2'
    shelf.mkdir(parents=True)
    for name in ('Fixture.iso','다른 게임.iso'):
        rom=shelf/name
        rom.touch()
        env=launch_env(data,rom)
        assert env['BANANA_OWNER_ARMSX2_PROFILE_V1']=='1'
        for run in runs:
            opts=choices(run/'data','ps2/'+name,'ps2')
            if name=='Fixture.iso':
                assert opts==expected and geometry(opts)==('960x540',64+960*540*4)
                for row in ROWS:
                    key='ps2_resolution' if row[0]=='resolution' else row[0]
                    if key in opts:assert row[4] in env
            else:assert not opts and geometry(opts)==('640x360',64+640*360*4)
print('PASS 18 PS2 menu captures, two output sizes and separate Korean fixture')

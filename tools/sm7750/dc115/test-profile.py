"""Exercise the actual script entry point under the target interpreter."""
from pathlib import Path
import os, runpy, sys, io, contextlib
from unittest.mock import patch
root,tmp=map(Path,sys.argv[1:])
helper=root/'usr/libexec/banana/sm7750/dc/profile.py'
key='dreamcast/한글 게임.chd'
os.environ['BANANA_GAME_KEY']=key
(tmp/'emulator-defaults.conf').write_text('dreamcast.resolution = 2\ndreamcast.vsync = off\ndreamcast.frameskip = 1\ndreamcast.fps = on\n')
(tmp/'rpg-per-game.conf').write_text(key.encode().hex()+'.resolution = 3\n')
original=Path.read_text
def board_read(p,*args,**kwargs):
    if str(p)=='/etc/banana/board': return selected+'\n'
    return original(p,*args,**kwargs)
real_open=os.open
def fixture_open(p,*args,**kwargs):
    if str(p).startswith('/data/banana/'): p=tmp/Path(p).name
    return real_open(p,*args,**kwargs)
with patch.object(Path,'read_text',board_read), patch.object(os,'open',fixture_open):
    for selected in ('retroid-duo','retroid-duo-lite-plus','duolite',''):
        for model in ('retroid-duo','retroid-duo-lite-plus'):
            os.environ['BANANA_BOARD']=model
            buf=io.StringIO()
            try:
                with contextlib.redirect_stdout(buf):runpy.run_path(str(helper),run_name='__main__')
            except SystemExit as exc:
                assert exc.code==1 and selected!=model
                continue
            assert selected==model
            assert set(buf.getvalue().strip().split(','))=={'config:rend.Resolution=1440','config:ta.skip=1','config:rend.vsync=no','config:rend.ShowFPS=yes'},buf.getvalue()
print('PASS exact shared models, six rejected pairs, four video options and game override')

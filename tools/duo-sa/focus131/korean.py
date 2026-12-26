"""Run installed launchers' profile merge with identical basenames and distinct game keys."""
from pathlib import Path
import sys
fixture=Path(__file__).resolve().parent.parent/'ps2/evdev/profile106.py'
source=fixture.read_text()
marker='with tempfile.TemporaryDirectory() as tmp:'
if source.count(marker)!=1:
    raise ValueError('unexpected profile test harness')
exec(compile(source.split(marker)[0],str(fixture),'exec'))
with tempfile.TemporaryDirectory() as tmp:
    base=Path(tmp).resolve()
    data=base/'banana'
    data.mkdir()
    paths=['아케이드/레이싱 게임 (한글).iso','별도 폴더/레이싱 게임 (한글).iso','레이싱 게임 (한글).iso']
    for name in paths:
        rom=base/'roms/ps2'/name
        rom.parent.mkdir(parents=True,exist_ok=True)
        rom.touch()
    profiles=[('1.5','-1','1','2','960x540'),('2','-2','0','1.5','640x360')]
    defaults=('1','0','1','2','640x360')
    (data/'emulator-defaults.conf').write_text(''.join(f'ps2.{k} = {v}\n' for k,v in zip(keys,defaults[:-1])))
    conf=data/'rpg-per-game.conf'
    lines=[]
    for name, profile in zip(paths,profiles):
        prefix=('ps2/'+name).encode().hex()
        lines.extend(f'{prefix}.{k} = {v}\n' for k,v in zip(keys,profile))
    for order in (lines,lines[::-1]):
        conf.write_text(''.join(order))
        for name, profile in zip(paths,[*profiles,defaults]):
            check(name,profile)
    conf.unlink()
    for name in paths:
        check(name,defaults)
    print('PASS',launcher.name,'9 Korean paths, duplicate filenames, per-game settings and fallback')

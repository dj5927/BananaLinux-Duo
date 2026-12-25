from pathlib import Path
import sys
a,b=map(Path,sys.argv[1:])
names={p.name for p in a.glob('*.png')}
if len(names)!=35 or names!={p.name for p in b.glob('*.png')}:
    raise SystemExit('wrong dashboard inventory')
names.add('data/rpg-per-game.conf')
for name in sorted(names):
    if (a/name).read_bytes()!=(b/name).read_bytes():
        raise SystemExit('mismatch '+name)
lines=(b/'data/rpg-per-game.conf').read_text().splitlines()
for option in ('ps2_resolution = 1','ee_cycle_rate = 0','ee_cycle_skip = 0',
               'turbo_speed = 1.5','ps2_output = 960x540'):
    key='ps2/Fixture.iso'.encode().hex()+'.'+option
    if [line for line in lines if line.partition('=')[0].strip()==key.partition('=')[0].strip()] != [key]:
        raise SystemExit('missing, changed or duplicate '+key)
print(b.name,'PASS 35 frames and game settings')

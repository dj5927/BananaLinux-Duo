import sys
from pathlib import Path
s=Path(sys.argv[1]).read_text()
prefix=b'ps2/Fixture.iso'.hex()+'.'
for key,value in dict(ps2_resolution='1.5',ee_cycle_rate='-1',ee_cycle_skip='1',turbo_speed='2').items():
    lines=[v.strip() for k,sep,v in map(lambda x:x.partition("="),s.splitlines()) if sep and k.strip()==prefix+key]
    if lines!=[value]:raise ValueError(s[:800])
print('PASS all four PS2 rows')

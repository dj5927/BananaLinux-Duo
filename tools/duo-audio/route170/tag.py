"""Number each synthetic game frame with two exact, low-amplitude PCM samples."""
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
a=s.index('            float v=pos>=9600')
b=s.index('pos++;',a)
Path('tagged.c').write_text(s[:a]+'''            samples[2*i]=pos<9600 ? (1200+(pos%100)*48)/32768.0f : 0;
            samples[2*i+1]=pos<9600 ? -(1200+(pos/100)*48)/32768.0f : 0;
            '''+s[b:])
p=Path('handoff.py')
s=p.read_text()
a=s.index('    if len(game) != 9600:')
b=s.index("    print('PASS 9600 continuous",a)
s=s[:a]+'''    expected=0
    for i,offset in enumerate(game):
        lo=round((buf[offset]-1200)/48)
        hi=round((-buf[offset+1]-1200)/48)
        index=hi*100+lo
        if not (0<=lo<100 and 0<=hi<96 and
                abs(buf[offset]-1200-lo*48)<=4 and abs(buf[offset+1]+1200+hi*48)<=4):
            raise ValueError(('invalid stereo tag',i,buf[offset],buf[offset+1]))
        if index!=expected:
            raise ValueError(('tag discontinuity',expected,index,'delta',index-expected))
        if offset!=game[0]+i*2:
            raise ValueError(('silence before frame',index,(offset-game[0])//2-i))
        expected+=1
    if expected!=9600:raise ValueError(('truncated tail',expected,9600-expected))
'''+s[b:]
p.write_text(s)
ns={}
exec(s[s.index('def verify(buf, blocks):'):],ns)
def test(seq,expected):
    samples=[v for i in seq for v in (1200+i%100*48,-1200-i//100*48)]
    try:ns['verify'](samples,[[],[],list(range(0,len(samples),2)),[],[]])
    except ValueError as e:
        if e.args[0]!=expected:raise
    else:assert expected is None
ids=list(range(9600))
test(ids,None)
test(ids[512:],('tag discontinuity',0,512,'delta',512))
test(ids[:2048]+ids[2560:],('tag discontinuity',2048,2560,'delta',512))
test(ids[:-512],('truncated tail',9088,512))
test(ids[:512]+ids,('tag discontinuity',512,0,'delta',-512))
# Preserve worker timing before the temporary sink disappears.
p=Path('graph.py')
s=p.read_text()
anchor="            log=t/'pipewire.log'"
assert s.count(anchor)==1
p.write_text(s.replace(anchor,"""            home=t/'home.log'
            if home.exists():
                for line in home.read_text(errors='replace').splitlines():
                    if 'menu-audio' in line:print('worker',bits,line,flush=True)
"""+anchor))

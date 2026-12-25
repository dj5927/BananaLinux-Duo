"""Report incomplete trials separately. A graph warning remains visible even with intact audio."""
import re,sys
from pathlib import Path
bad=False
for mode in ('0','1'):
    rows=[Path(f'pair-{i}-{mode}.log').read_text() for i in range(1,int(sys.argv[1])+1)]
    text='\n'.join(rows)
    complete=sum(all(r.count(key)==2 for key in ('PASS 9600','PipeWire graph xrun messages:','SDL3 frames=960')) and
                 'failed' not in r and 'Traceback' not in r for r in rows)
    xruns=sum(map(int,re.findall(r'PipeWire graph xrun messages: (\d+)',text)))
    targets=list(map(int,re.findall(r'PipeWire target xrun messages: (\d+)',text)))
    underruns=text.count('underrun occurred')
    losses=re.findall(r"ValueError: \('game frame count', (\d+)\)",text)
    print('candidate' if mode=='1' else 'stock','pairs passed',complete,'/',len(rows),
          'captures',text.count('SDL3 frames='),'intact',text.count('PASS 9600'),
          'graph xruns',xruns,'target xruns',sum(targets) if len(targets)==len(rows)*2 else 'incomplete','ALSA underruns',underruns,'wrong lengths',losses)
    if complete!=len(rows) or xruns or underruns or any(targets) or len(targets)!=2*len(rows):bad=True
sys.exit(int(bad))

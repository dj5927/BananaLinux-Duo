"""Report every round including rejected captures. Never count incomplete samples."""
from pathlib import Path
import re
from statistics import median
rejected=False
for name in ('stock','short'):
    values=[]
    logs=sorted(Path('.').glob(name+'[0-9]*.log'))
    if logs!=[Path(f'{name}{i}.log') for i in range(1,4 if name=='stock' else 8)]:
        raise ValueError('missing or extra rounds for '+name)
    good=0
    for log in logs:
        s=log.read_text()
        times=list(map(int,re.findall('ready_release_ms=(\\d+)',s)))
        ok=len(times)==4 and not any(t in s for t in ['FAIL','Traceback','"graph xrun"','"target xrun"'])
        for fmt in ('S16LE','S32LE'):
            ok &= len(re.findall('^'+fmt+' [0-9]+ frames captured$',s,re.M))==1
        for cue,n in [('scroll',1679),('ready',22080)]:
            errors=re.findall('^'+cue+r'\.wav '+str(n)+r' frames max difference (\d+)$',s,re.M)
            ok &= len(errors)==4 and all(int(x)<=4 for x in errors)
        for kind in ('target','graph'):
            ok &= re.findall('PipeWire '+kind+r' xrun messages: (\S+)',s)==['0','0']
        ok &= s.count('PASS 9600 continuous stereo frames in SDL3')==2
        if ok:
            values+=times
            good+=1
        else:
            print('REJECT',log)
    print(name,'clean',good,'of',len(logs),'median release ms',median(values),'samples',len(values))
    if good!=len(logs): rejected=True; print('NOT QUALIFIED',name)
if rejected: raise SystemExit(1)

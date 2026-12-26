"""Require both formats, all cues, the complete stereo tone and both xrun counters."""
import re,sys
from pathlib import Path
from statistics import median
def check(s,*,launch=False):
    for fmt in ('S16LE','S32LE'):
        if len(re.findall('^'+fmt+r' \d+ frames captured$',s,re.M))!=1:return False
    second=('ready',22080) if launch else ('select',6720)
    if ('select.wav' if launch else 'ready.wav') in s:return False
    for cue,length in [('scroll',1679),second]:
        errors=re.findall(r'^'+cue+r'\.wav '+str(length)+r' frames max difference (\d+)$',s,re.M)
        if len(errors)!=4 or any(int(x)>4 for x in errors):return False
    for kind in ('graph','target'):
        counts=re.findall(r'^PipeWire '+kind+r' xrun messages: (\S+)$',s,re.M)
        if counts!=['0','0']:return False
    if s.count('PASS 9600 continuous stereo frames in SDL3')!=2:return False
    return not any(x in s.lower() for x in ('traceback','failed','underrun','overrun','"graph xrun"','"target xrun"'))
if __name__=='__main__':
    rows=[Path(f).read_text() for f in sys.argv[1:]]
    if not rows:raise SystemExit('missing logs')
    ok=sum(map(check,rows))
    print('clean',ok,'of',len(rows))
    for label in ('init','close'):
        vals=[int(x) for r in rows for x in re.findall(r'\b'+label+r'=(\d+)',r)]
        if vals:print(label,len(vals),'median ms',median(vals))
    raise SystemExit(int(ok!=len(rows)))

"""Summarize virtual-device timings without treating a retry as a first-pass success."""
import json, re, sys
from pathlib import Path

def windows(text):
    results=[]
    for line in text.splitlines():
        prefix='Observed phases (us) '
        if not line.startswith(prefix):
            continue
        samples=json.loads(line[len(prefix):])
        events={}
        for t,event in samples:
            events.setdefault(event,[]).append(t)
        first,second=events['cue accepted']
        launch,=events['launch']
        back,=events['return']
        if not 0<=first<launch<back<=second:
            raise ValueError('incomplete or out-of-order timing window')
        xruns=[('menu' if t<launch else 'game' if t<back else 'return',t)
               for t,event in samples if 'xrun' in event]
        results.append(dict(first_accepted_us=first,return_accepted_us=second-back,xruns=xruns))
    if len(results)!=2:
        raise ValueError('need two complete virtual capture windows')
    for which in ('target','graph'):
        counts=re.findall(r'^PipeWire '+which+r' xrun messages: (\d+)$',text,re.M)
        if len(counts)!=2:
            raise ValueError('missing xrun counters')
        for result,n in zip(results,counts):
            result[which]=int(n)
    return results

if __name__=='__main__':
    clean=True
    for name in sys.argv[1:]:
        samples=windows(Path(name).read_text())
        print(Path(name).name,json.dumps(samples))
        clean &= not any(s['xruns'] or s['target'] or s['graph'] for s in samples)
    raise SystemExit(0 if clean and len(sys.argv)>1 else 1)

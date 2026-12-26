from pathlib import Path
import re,statistics,sys
sys.path.insert(0,sys.argv[1])
from check import check
failed=[]
for kind in ('stock','fast'):
    samples=[]
    for i in range(1,4):
        text=Path(f'{kind}{i}.log').read_text()
        times=re.findall(r'^HANDOFF (\d+) ms$',text,re.M)
        if not check(text) or len(times)!=4:
            failed.append(f'{kind}{i}.log')
        samples.extend(map(int,times))
    if samples:
        print(kind,'all timings including failures',len(samples),'ms min/median/max',
              min(samples),statistics.median(samples),max(samples))
if failed:raise SystemExit('failed waveform, timing or xrun checks: '+', '.join(failed))

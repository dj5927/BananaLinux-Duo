from pathlib import Path
from statistics import median
from report import read
import sys

logs = [Path(v) for v in sys.argv[1:]]
if not logs or len(set(f.resolve() for f in logs)) != len(logs):
    raise SystemExit("supply separate handoff logs")
rows = [row for f in logs for row in read(f).values()]
for key in ('cold','return'):
    times = [r[key]['request_to_sink_ms'] for r in rows]
    print(key,len(times),'request to virtual sink ms: median',round(median(times),2),
          'range',min(times),max(times))

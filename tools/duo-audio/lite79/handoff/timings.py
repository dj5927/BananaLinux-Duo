"""Compare the two launch paths with three menu-to-game request timings."""
from pathlib import Path
import re
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]/'sm7750/audio/graph/sdl3/startup'))
from check import check

def report(folder):
    failures = []
    for delay in (20, 120, 180):
        results = []
        for kind in ('stock', 'fast'):
            log = folder/f'{kind}{delay}.log'
            text = log.read_text()
            values = [int(v) for v in re.findall(r'^HANDOFF (\d+) ms$', text, re.M)]
            if len(values) != 4 or not check(text):
                failures.append(log.name)
                continue
            results.append(median(values))
        if len(results) == 2:
            a, b = results
            print(f'request {delay} ms, median release {a} -> {b} ms, change {b-a:+.1f} ms')
    if failures:
        raise SystemExit('failed: '+', '.join(failures))

if __name__ == '__main__':
    report(Path(sys.argv[1]))

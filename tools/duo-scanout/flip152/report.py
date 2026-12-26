"""Summarize complete DRM windows from a single game run, without echoing log text."""
import argparse
import json
from pathlib import Path
import re

ROW = re.compile(
    r'duo-flip submitted=(\d+) confirmed=(\d+) intervals=(\d+) '
    r'drm_fps=(\d+\.\d+) max_ms=(\d+\.\d+) resets=(\d+)'
)

def report(lines):
    last = resets = intervals = windows = 0
    elapsed = longest = 0.0
    slowest = None
    omitted = skipped = 0
    paused = resumed = False
    for line in lines:
        if line.strip() == 'duo-frame-break pause':
            paused = True
            continue
        if line.strip() == 'duo-frame-break resume':
            paused = False
            resumed = True
            continue
        if 'duo-flip ' not in line:
            continue
        m = ROW.fullmatch(line[line.index('duo-flip '):].strip())
        if not m:
            raise ValueError('incomplete display record')
        submitted, confirmed, n = map(int, m.group(1,2,3))
        hz, gap = map(float, m.group(4,5))
        reset = int(m[6])
        if (submitted != confirmed or n != 120 or not 0 < hz <= 1000 or
                not 0 < gap <= 500 or gap + 0.001 < 1000 / (hz + 0.005) or
                confirmed - last < n + (last == 0) or reset < resets):
            raise ValueError('invalid or mixed display records')
        omitted += confirmed - last - n - (last == 0)
        last, resets = confirmed, reset
        if paused or resumed:
            skipped += 1
            omitted += n
            resumed = False
            continue
        windows += 1
        intervals += n
        elapsed += n / hz
        longest = max(longest, gap)
        slowest = hz if slowest is None else min(hz, slowest)
    if not intervals:
        raise ValueError('no complete DRM measurement window')
    return dict(windows=windows, intervals=intervals, last_confirmed=last,
                weighted_display_hz=round(intervals/elapsed,2),
                slowest_window_hz=slowest, longest_gap_ms=longest,
                resets=resets, menu_windows_skipped=skipped, excluded_intervals_before_last_record=omitted)

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('logs',nargs='+',type=Path)
    failed=False
    for number,path in enumerate(parser.parse_args().logs,1):
        try:
            with path.open(errors='replace') as f:
                result=report(f)
        except (ValueError,OSError) as exc:
            result={'error':str(exc) if isinstance(exc,ValueError) else 'cannot read log'}
            failed=True
        print(json.dumps({'run':number,**result}))
    raise SystemExit(int(failed))

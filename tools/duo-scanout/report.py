"""Summarize the Lite frame probe, omitting titles and paths."""
import json
import re
import sys

FRAME = re.compile(
    r'duo-frame n=([1-9][0-9]{0,2}) span_ms=([0-9]{1,10}\.\d{2}) '
    r'presented_fps=([0-9]{1,8}\.\d{2}) read_ms=([0-9]{1,10}\.\d{3}) '
    r'rotate_hud_ms=([0-9]{1,10}\.\d{3}) flip_ms=([0-9]{1,10}\.\d{3})\s*$')


def summarize(lines):
    blit = False
    measured = True
    count = 0
    span = 0.
    totals = dict(read_ms=0., rotate_hud_ms=0., flip_ms=0.)
    for line in lines:
        # The older GLES blit bypasses BP_LiteReadTime. Its cached value
        # can remain zero or refer to a previous full-size fallback.
        if 'Lite GLES: 960x540 readback, 1080x1920 panel' in line:
            blit = True
        match = FRAME.search(line)
        if not match:
            continue
        n, ms, fps, *costs = map(float, match.groups())
        if n > 120 or ms <= 0 or abs(n*1000/ms - fps) > .1:
            continue
        if sum(costs[1:] if blit else costs)*n > ms + .002*n + .01:
            continue
        if not costs[0]:
            measured = False
        count += int(n)
        span += ms
        for key, val in zip(totals, costs):
            totals[key] += n*val
    if not count:
        raise ValueError('No valid complete frame samples')
    result = {k: round(v/count, 3) for k, v in totals.items()}
    result['unattributed_ms'] = round(max(0., span-sum(totals.values()))/count, 3)
    if blit or not measured:
        result['read_ms'] = result['unattributed_ms'] = None
    return dict(frames=count, presented_fps=round(count*1000/span, 2),
                mean_per_frame=result)


if __name__ == '__main__':
    try:
        print(json.dumps(summarize(sys.stdin), indent=2))
    except ValueError as error:
        sys.exit(str(error))

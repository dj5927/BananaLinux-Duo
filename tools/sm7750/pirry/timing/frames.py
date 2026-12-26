"""Collect only numbered Pirry frame timings from a completed private run."""
import json
import os
import re
import stat
import sys

NUMBER = rb'([0-9]{1,9}\.[0-9]{2})'
# The shipped SDL2 libraries use %.2f for span/FPS, %.3f for phases.
# Older captures and the original diagnostic fixtures round phases to %.2f.
PHASE = rb'([0-9]{1,9}\.[0-9]{2,3})'
ROW = re.compile(rb'duo-frame n=([1-9][0-9]{0,2}) span_ms=' + NUMBER +
                 b' presented_fps=' + NUMBER + b' read_ms=' + PHASE +
                 b' rotate_hud_ms=' + PHASE + b' flip_ms=' + PHASE)

def summary(data):
    windows = []
    paused = resumed = False
    excluded = 0
    for line in data.splitlines():
        if line == b'duo-frame-break pause':
            paused = True
            continue
        if line == b'duo-frame-break resume':
            paused = False
            resumed = True
            continue
        m = ROW.fullmatch(line)
        if not m:
            continue
        # SDL's accumulator is not reset by pausing. Its first emitted
        # window after resume still spans the lower-menu interval.
        if paused or resumed:
            excluded += 1
            resumed = False
            continue
        frames = int(m[1])
        span, fps, read, rotate, flip = map(float, m.groups()[1:])
        if frames > 120 or not 0 < span <= 60000 or not 0 < fps <= 240:
            continue
        # The SDL log rounds both elapsed time and measured frequency.
        if abs(fps * span - 1000 * frames) > (span + fps) * .006:
            continue
        if read + rotate + flip > span / frames + .03:
            continue
        windows.append((frames, span, read, rotate, flip))
    counts = {'windows': len(windows)}
    if excluded:
        counts['excluded_menu_windows'] = excluded
    if not windows:
        return counts
    total = sum(w[0] for w in windows)
    result = dict(counts, frames=total,
                  window_fps=round(total * 1000 / sum(w[1] for w in windows), 2))
    for index, key in enumerate(('read_ms','rotate_hud_ms','flip_ms'), 2):
        result[key] = round(sum(w[index]*w[0] for w in windows) / total, 3)
    return result

def collect(path):
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        s = os.fstat(fd)
        if not stat.S_ISREG(s.st_mode) or s.st_nlink != 1:
            raise ValueError('expected one regular file')
        start = max(0, s.st_size - 65536)
        data = os.pread(fd, 65536, start)
        return summary(data.partition(b'\n')[2] if start else data)
    finally:
        os.close(fd)

if __name__=='__main__':
    print(json.dumps(collect(sys.argv[1])))

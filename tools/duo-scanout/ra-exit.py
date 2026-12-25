"""Print only numeric exit timings from the end of one Lite game.log."""
import json
import os
import re
import stat
import sys

PHASE = re.compile(rb'run-retroarch: Duo exit phase=(child-reaped|sync-begin|sync-done) '
                   rb'uptime_s=([0-9]{1,12})\.([0-9]{2}) status=([0-9]{1,3})')
AUDIO = re.compile(rb'\[ALSA\] Duo audio drop_ms=([0-9]{1,9}) close_ms=([0-9]{1,9})')


def recent(path):
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, 'rb') as stream:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise ValueError('regular log required')
        start = max(0, info.st_size - 65536)
        stream.seek(max(0, start - 1))
        data = stream.read(65537 if start else 65536)
        if start:
            data = data.partition(b'\n')[2]
        return data.split(b'\n')[:-1]


def summarize(lines):
    start = begin = status = result = None
    audio = []
    for line in lines:
        if line.startswith(b'run-retroarch: Duo exit phase='):
            m = PHASE.fullmatch(line)
            if not m or int(m[4]) > 255:
                start = begin = result = None
                continue
            phase = m[1]
            now = int(m[2]) * 1000 + int(m[3]) * 10
            code = int(m[4])
            if phase == b'child-reaped':
                start, status, audio, begin, result = now, code, [], None, None
            elif start is None or now < start or status != code:
                start = result = None
            elif phase == b'sync-begin' and begin is None:
                begin = now
            elif phase == b'sync-done' and begin is not None and now >= begin:
                result = dict(status=status, cleanup_before_sync_ms=begin-start,
                              sync_ms=now-begin, resolution_ms=10, audio=audio)
                start = None
            else:
                start = result = None
        elif start is not None and begin is None:
            m = AUDIO.fullmatch(line)
            if m:
                audio.append(dict(drop_ms=int(m[1]), close_ms=int(m[2])))
                audio = audio[-4:]
    if result is None:
        raise ValueError('no complete exit record')
    return result


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('usage: python3 ra-exit.py game.log')
    try:
        print(json.dumps(summarize(recent(sys.argv[1]))))
    except (OSError, ValueError):
        sys.exit('No readable complete Lite exit record')

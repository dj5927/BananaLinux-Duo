"""Time first active stereo transfers in the synthetic ARM64 handoff."""
import json
from pathlib import Path
import re
import sys


def measure(home, server, bits):
    cues = re.findall(r'first-cue accepted_ms=(\d+) clock_ms=(\d+)', home)
    hits = re.findall(r'^arrival_us=(\d+) frame=(\d+) count=(\d+) bits=(\d+)$', server, re.M)
    if len(cues)!=2 or len(hits)!=5:
        raise ValueError('expected two requests and five bursts')
    previous = -1
    for stamp, frame, count, width in hits:
        if int(stamp)<=previous or int(frame)>=int(count) or int(width)!=bits:
            raise ValueError('invalid transfer')
        previous = int(stamp)
    requested = re.findall(r'^requested_us=(\d+)$', home, re.M)
    if requested and len(requested)!=2:
        raise ValueError('missing explicit request time')
    results = {}
    for name, cue, index in zip(('cold','return'), cues, (0,3)):
        accepted, clock = map(int, cue)
        delta = int(hits[index][0])/1000-clock
        # UI timestamps have millisecond resolution. Do not hide negative readings.
        if delta < -1 or (index and int(hits[2][0]) >= (clock-accepted+1)*1000):
            raise ValueError('inconsistent clocks or overlapping signals')
        latency = delta+accepted
        if requested:
            start = int(requested[index//3])
            if abs((clock-accepted)*1000-start)>5000:
                raise ValueError('mismatched request clocks')
            latency = (int(hits[index][0])-start)/1000
            if latency<0:
                raise ValueError('transfer predates request')
        results[name] = dict(accepted_ms=accepted, to_sink_ms=round(delta,2),
                             request_to_sink_ms=round(latency,2))
    return results


def read(path):
    text=path.read_text()
    folders=re.findall(r'^(/(?:dev/shm|tmp)/sm-pcm-[a-zA-Z0-9_-]+)$',text,re.M)
    if len(set(folders))!=2 or len(folders)!=2:
        raise ValueError('expected separate S16LE and S32LE directories')
    reports={}
    for bits, directory in zip((16,32), folders):
        root=Path(directory)
        reports[bits]=measure((root/'home.log').read_text(), (root/'pipewire.log').read_text(), bits)
    return reports


if __name__ == '__main__':
    if not sys.argv[1:]:
        raise SystemExit('supply a handoff log')
    for name in sys.argv[1:]:
        print(name,json.dumps(read(Path(name))))

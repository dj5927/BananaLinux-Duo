"""Compare the end of each synthetic selection cue with waitReleased."""
from pathlib import Path
from statistics import median
import re
import sys


def measure(home, server, width):
    hits = re.findall(r'^arrival_us=(\d+) frame=\d+ count=\d+ bits=(\d+)$', server, re.M)
    ends = list(map(int, re.findall(r'^end_transfer_us=(\d+)$', server, re.M)))
    releases = list(map(int, re.findall(r'^released_us=(\d+)$', home, re.M)))
    costs = list(map(int, re.findall(r'^HANDOFF (\d+) ms$', home, re.M)))
    if (len(hits), len(ends), len(releases), len(costs)) != (5, 5, 2, 2):
        raise ValueError('incomplete transfer or release sequence')
    previous = 0
    for (start, bits), end in zip(hits, ends):
        if int(bits) != width or not previous < int(start) <= end:
            raise ValueError('bad format or transfer order')
        previous = end
    if not int(hits[0][0]) < releases[0] < int(hits[2][0]) < releases[1]:
        raise ValueError('release outside the expected game interval')
    return [(cost, (stamp - ends[index])/1000)
            for index, stamp, cost in zip((1, 4), releases, costs)]


def collect(text):
    dirs = re.findall(r'^(/(?:dev/shm|tmp)/sm-pcm-[a-zA-Z0-9_-]+)$', text, re.M)
    if len(dirs) != 2 or dirs[0] == dirs[1]:
        raise ValueError('expected two different output folders')
    rows = []
    for folder, bits in zip(dirs, (16, 32)):
        base = Path(folder)
        rows.extend(measure((base/'home.log').read_text(), (base/'pipewire.log').read_text(), bits))
    return rows


def report(paths, check):
    failed = False
    for path in paths:
        text = path.read_text()
        rows = collect(text)
        costs, gaps = zip(*rows)
        clean = check(text)
        print(path.name, 'release_ms', median(costs), 'min_gap_ms', min(gaps),
              'wave_and_xrun', clean, rows)
        failed |= min(gaps) <= 0 or not clean
    return int(failed)


if __name__ == '__main__':
    if len(sys.argv)<3:
        raise SystemExit('usage: margin.py STARTUP_DIR LOG ...')
    sys.path.insert(0, sys.argv[1])
    from check import check
    sys.exit(report(map(Path, sys.argv[2:]), check))

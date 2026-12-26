"""Locate reported xruns on the host log clock. No speaker timing inferred."""
import json
from pathlib import Path
import sys


def summarize(rows):
    phase = 'startup'
    origin = 0
    last = 0
    findings = []
    for stamp, event in rows:
        if type(stamp) is not int or stamp < last or not isinstance(event, str):
            raise ValueError('invalid timestamp or event')
        last = stamp
        if event == 'launch':
            if phase != 'startup':
                raise ValueError('unexpected launch')
            phase, origin = 'game', stamp
        elif event == 'game exited':
            if phase != 'game':
                raise ValueError('unexpected exit')
            phase, origin = 'exit', stamp
        elif event == 'return':
            if phase != 'exit':
                raise ValueError('unexpected return')
            phase, origin = 'home', stamp
        elif event in ('graph xrun', 'target xrun'):
            findings.append(dict(kind=event, phase=phase, elapsed_us=stamp-origin))
    if phase != 'home':
        raise ValueError('incomplete handoff')
    return findings


def inspect(text):
    results = []
    counts = {'graph': [], 'target': []}
    prefix = 'Observed phases (us) '
    for line in text.splitlines():
        if line.startswith(prefix):
            results.append(summarize(json.loads(line[len(prefix):])))
        for name in counts:
            marker = f'PipeWire {name} xrun messages: '
            if line.startswith(marker):
                counts[name].append(int(line[len(marker):]))
    if not results:
        raise ValueError('no phase traces')
    for name in counts:
        measured = [sum(item['kind'] == name+' xrun' for item in row) for row in results]
        if measured != counts[name]:
            raise ValueError(f'unmatched {name} counts')
    return results


if __name__ == '__main__':
    if not sys.argv[1:]:
        raise SystemExit('supply handoff logs recorded with --phase-trace')
    failed = False
    for arg in sys.argv[1:]:
        rows = inspect(Path(arg).read_text())
        print(Path(arg).name, json.dumps(rows))
        failed |= any(rows)
    sys.exit(int(failed))

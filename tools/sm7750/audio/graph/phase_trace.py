"""Observe host-side log arrivals on a single monotonic time base."""
import json
import threading
import time
from contextlib import contextmanager


@contextmanager
def trace(folder, enabled=True):
    if not enabled:
        yield lambda name: None
        return
    origin = time.monotonic_ns()
    done = threading.Event()
    rows = []
    def mark(name):
        rows.append(((time.monotonic_ns()-origin)//1000, name))
    def monitor():
        events = {
            'home.log': [(b'first-cue accepted_ms=', 'cue accepted'),
                         (b'drop_ms=', 'menu PCM closed')],
            'pipewire.log': [(b'graph xrun', 'graph xrun'), (b'debug_xrun_target', 'target xrun')],
            'retroarch.log': [(b'[Core] Loading dynamic', 'core load'),
                              (b'[Content] Loading content', 'content load'),
                              (b'[Audio] Set audio input rate', 'audio setup'),
                              (b'[ALSA] Using FLOAT_LE', 'audio open'),
                              (b'[ALSA] Initialized PLAYBACK', 'game PCM ready'),
                              (b'[Core] Unloading game','game unloading')],
        }
        offsets = {k:0 for k in events}
        tails = {k:b'' for k in events}
        while True:
            final = done.wait(.005)
            for filename, markers in events.items():
                path = folder/filename
                try:
                    if path.stat().st_size <= offsets[filename]:
                        continue
                    with path.open('rb') as f:
                        f.seek(offsets[filename])
                        data = tails[filename]+f.read()
                        offsets[filename] = f.tell()
                except FileNotFoundError:
                    continue
                lines = data.split(b'\n')
                tails[filename] = lines.pop()
                for line in lines:
                    for marker, name in markers:
                        if marker in line:
                            mark(name)
            if final:
                return
    errors = []
    def capture():
        try:
            monitor()
        except Exception as exc:
            errors.append(exc)
    worker = threading.Thread(target=capture)
    worker.start()
    try:
        yield mark
    finally:
        done.set()
        worker.join()
        if errors:
            raise errors[0]
        ordered = sorted(rows, key=lambda row: row[0])
        (folder/'phases.json').write_text(json.dumps(ordered,indent=2))
        print('Observed phases (us)', json.dumps(ordered), flush=True)

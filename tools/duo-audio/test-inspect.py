"""Check cancellation during a slow startup probe with real subprocesses."""
from pathlib import Path
import os
import sys
import tempfile
import threading
import time

import front_audio as a


def test(root):
    a.ROOT = root
    marker = root/'started'
    with a.audio_lock('direct-request') as graph, a.audio_lock('direct-request') as guest:
        def inspect(code):
            return a.inspect_server([sys.executable, '-c', code], dict(os.environ), graph)
        assert inspect('print("ready")') == b'ready\n'
        assert inspect('raise SystemExit(1)') is None
        result = []
        code = f'import time; open({str(marker)!r}, "w").close(); time.sleep(6)'
        worker = threading.Thread(target=lambda: result.append(inspect(code)))
        worker.start()
        deadline = time.monotonic() + 2
        while not marker.exists() and time.monotonic() < deadline:
            time.sleep(.005)
        assert marker.exists() and a.claim(guest)
        start = time.monotonic()
        worker.join(1)
        assert not worker.is_alive() and result == [None]
        assert inspect('print("must not run")') is None
        print('PASS startup probe cancelled and reaped in %.1f ms' % ((time.monotonic()-start)*1000))


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        test(Path(tmp))

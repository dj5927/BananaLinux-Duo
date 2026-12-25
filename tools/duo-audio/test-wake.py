"""Exercise the private Lite supervisor's real file locks, no sound hardware."""
import os
from pathlib import Path
import tempfile
import threading
import time

import front_audio as a


def measure(root):
    a.ROOT = root
    a.CLIENT = root/'playback.conf'
    a.READY = root/'ready'
    a.ROUTE = root/'route'
    a.ROUTE.write_text('direct')
    a.route_snapshot = lambda: ('direct', None)
    a.stopping = False
    idle = threading.Event()
    transition = a.transition

    def observe(*args):
        state = transition(*args)
        if state == 'stay':
            idle.set()
        return state

    a.transition = observe
    samples = []
    with a.audio_lock('direct-request') as req, a.audio_lock('pcm-owner') as owner:
        worker = threading.Thread(target=a.serve, args=({}, req, owner), daemon=True)
        worker.start()
        try:
            for _ in range(6):
                if not idle.wait(5):
                    raise TimeoutError('no idle server')
                idle.clear()
                start = time.monotonic()
                with a.direct_pcm():
                    samples.append(round((time.monotonic()-start)*1000, 1))
                    assert a.CLIENT.read_text() == a.MUTE
                    with a.audio_lock('pcm-owner') as other:
                        assert not a.claim(other)
        finally:
            a.stopping = True
            worker.join(5)
            a.transition = transition
            assert not worker.is_alive()
    print('idle request to exclusive ownership (ms):', samples, flush=True)
    return samples


def check(root):
    fifo = root/'direct-wake'
    assert fifo.is_fifo()
    assert a.wake_fd(False) is None
    fd = a.wake_fd(True)
    assert fd is not None and not os.get_inheritable(fd)
    try:
        a.wake_server()
        assert os.read(fd, 1) == b'1'
        os.chmod(fifo, 0o644)
        assert a.wake_fd(True) is None
        os.chmod(fifo, 0o600)
        os.link(fifo, root/'extra')
        assert a.wake_fd(False) is None
    finally:
        os.close(fd)
    fifo.unlink()
    fifo.symlink_to(root/'route')
    assert a.wake_fd(True) is None
    a.wake_server()
    assert a.ROUTE.read_text() == 'direct'
    fifo.unlink()
    fifo.write_text('leave alone')
    a.wake_server()
    assert fifo.read_text() == 'leave alone'


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        samples = measure(path)
        check(path)
        assert sorted(samples)[3] < 100, samples
        print('PASS wakeup, descriptor isolation and invalid endpoints')

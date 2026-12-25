"""Exercise shared client and direct-owner transitions with no audio device."""
import os
from pathlib import Path
import tempfile
import threading
import time

import front_audio as a


def wait(check):
    until = time.monotonic() + 5
    while not check():
        if time.monotonic() >= until:
            raise TimeoutError('route did not converge')
        time.sleep(.01)


def test(root):
    a.ROOT = root
    a.CLIENT = root/'playback.conf'
    a.READY = root/'ready'
    a.ROUTE = root/'route'
    a.ROUTE.write_text('direct')
    a.route_snapshot = lambda: (a.ROUTE.read_text(), None)
    a.stopping = False
    with a.audio_lock('direct-request') as req, a.audio_lock('pcm-owner') as owner:
        worker = threading.Thread(target=a.serve, args=({}, req, owner), daemon=True)
        worker.start()
        try:
            wait(lambda: a.CLIENT.exists() and a.CLIENT.read_text() == 'direct')
            for i in range(3):
                with a.direct_pcm():
                    assert a.CLIENT.read_text() == a.MUTE
                    with a.audio_lock('pcm-owner') as graph:
                        assert not a.claim(graph)
                    try:
                        with a.direct_pcm():
                            raise AssertionError('concurrent guest')
                    except OSError:
                        pass
                    a.ROUTE.write_text(str(i))
                    time.sleep(.075)
                    assert a.CLIENT.read_text() == a.MUTE
                wait(lambda: a.CLIENT.read_text() == str(i))
        finally:
            a.stopping = True
            worker.join(5)
            assert not worker.is_alive()
    with a.direct_pcm():
        with a.audio_lock("pcm-owner") as existing:
            assert not os.get_inheritable(existing.fileno()) and not a.claim(existing)
    (root/'direct-request').unlink()
    (root/'direct-request').symlink_to(root/'route')
    try:
        with a.direct_pcm():
            raise AssertionError('symlink lock')
    except OSError:
        pass


if __name__ == '__main__':
    for conf in ('', '/tmp/client.conf', '/usr/share/banana/front-audio/client.conf'):
        env = {}
        a.inherit_front_audio(env, dict(ALSA_CONFIG_PATH=conf, PIPEWIRE_REMOTE='other',
                                       PIPEWIRE_RUNTIME_DIR='/tmp', LD_PRELOAD='foreign'))
        if conf.startswith('/usr/'):
            assert env == dict(ALSA_CONFIG_PATH=conf, PIPEWIRE_REMOTE='banana-front',
                               PIPEWIRE_CONFIG_DIR='/usr/share/pipewire',
                               PIPEWIRE_RUNTIME_DIR='/run/banana/front-audio')
        else:
            assert not env
    with tempfile.TemporaryDirectory() as tmp:
        test(Path(tmp))
    print('PASS canonical client, exclusive handoff, route change, release and lock rejection')

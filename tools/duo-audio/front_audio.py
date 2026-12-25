#!/usr/bin/python3
"""One private playback graph for the Duo Lite UI and inherited game clients."""
import contextlib
import fcntl
import stat
import json
import os
from pathlib import Path
import re
import select
import signal
import subprocess as sp
import time

ROOT = Path('/run/banana/front-audio')
ROUTE = Path('/run/banana/asound.conf')
CLIENT = ROOT / 'playback.conf'
READY = ROOT / 'ready'
SINK = 'banana-local'
SERVER = 'banana-front'
OFF = Path('/data/banana/front-audio.off')
MUTE = 'pcm.!default { type asym playback.pcm "null" capture.pcm "null" }\n'
LOCAL = re.compile(r'"hw:([0-9]{1,3}),([01])"')
stopping = False


def inherit_front_audio(env, source):
    # These launchers deliberately discard arbitrary process configuration.
    # Recreate only the canonical client tuple selected by banana-ui-session.
    if source.get('ALSA_CONFIG_PATH') == '/usr/share/banana/front-audio/client.conf':
        env.update(ALSA_CONFIG_PATH='/usr/share/banana/front-audio/client.conf',
                   PIPEWIRE_RUNTIME_DIR='/run/banana/front-audio',
                   PIPEWIRE_CONFIG_DIR='/usr/share/pipewire',
                   PIPEWIRE_REMOTE=SERVER)


def audio_lock(name):
    fd = os.open(ROOT / name, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW |
                 os.O_CLOEXEC | os.O_NONBLOCK, 0o600)
    st = os.fstat(fd)
    if not stat.S_ISREG(st.st_mode) or st.st_uid or st.st_nlink != 1 or st.st_mode & 0o077:
        os.close(fd)
        raise OSError('unsafe front audio lock')
    return os.fdopen(fd, 'r+b')


def claim(stream):
    try:
        fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except BlockingIOError:
        return False


def requested(stream):
    if not claim(stream):
        return True
    fcntl.flock(stream, fcntl.LOCK_UN)
    return False


def wake_fd(server):
    # Advisory only. A stale or unavailable FIFO must not grant PCM ownership.
    path = ROOT / 'direct-wake'
    try:
        if server:
            try:
                os.mkfifo(path, 0o600)
            except FileExistsError:
                pass
        if not stat.S_ISFIFO(path.lstat().st_mode):
            return None
        flags = os.O_RDWR if server else os.O_WRONLY
        fd = os.open(path, flags | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
        try:
            st = os.fstat(fd)
            if stat.S_ISFIFO(st.st_mode) and not st.st_uid and st.st_nlink == 1 and not st.st_mode & 0o077:
                return fd
        except OSError:
            pass
        os.close(fd)
    except OSError:
        pass
    return None


def wake_server():
    fd = wake_fd(False)
    if fd is not None:
        try:
            os.write(fd, b'1')
        except OSError:
            pass  # The periodic ownership check remains the fallback.
        finally:
            os.close(fd)


def wait_request(fd, seconds):
    if fd is None:
        time.sleep(seconds)
        return
    poller = select.poll()
    poller.register(fd, select.POLLIN)
    if poller.poll(round(1000 * seconds)):
        try:
            os.read(fd, 4096)
        except BlockingIOError:
            pass


@contextlib.contextmanager
def direct_pcm():
    # The guest cannot see the PipeWire socket inside its private namespace.
    # Hold both locks in the supervising process, never in the game.
    if not ROOT.exists() and not ROOT.is_symlink():
        if os.environ.get('ALSA_CONFIG_PATH') == '/usr/share/banana/front-audio/client.conf':
            raise OSError('front audio runtime unavailable')
        yield
        return
    st = ROOT.lstat()
    if not stat.S_ISDIR(st.st_mode) or st.st_uid or st.st_mode & 0o077:
        raise OSError('unsafe front audio directory')
    with audio_lock('direct-request') as request, audio_lock('pcm-owner') as owner:
        if not claim(request):
            time.sleep(.01)
            if not claim(request):
                raise OSError('another direct PCM request is active')
        wake_server()
        deadline = time.monotonic() + 3
        while not claim(owner):
            if time.monotonic() >= deadline:
                raise TimeoutError('playback server did not release the device')
            time.sleep(.01)
        yield


def client_route(route, cards):
    # Only replace playback. Preserve capture, hardware control and EQ on the
    # original server route. Other transports remain entirely under bananad.
    if any(s in route for s in ('bluealsa', 'dmix', 'pipewire', 'null')):
        return None
    lines = route.splitlines(keepends=True)
    prefix = 'pcm.!default { type asym playback.pcm '
    candidates = [i for i, line in enumerate(lines) if line.startswith(prefix)]
    if len(candidates) != 1:
        return None
    i = candidates[0]
    play, sep, capture = lines[i].partition(' capture.pcm ')
    matches = LOCAL.findall(play)
    if not sep or len(matches) != 1 or not play.startswith(prefix + '{ type plug '):
        return None
    card, pcm = matches[0]
    if not re.search(r'^\s*' + card + r'\s+\[RetroidPocketDu(?:oLite)?\s*\]', cards, re.M | re.I):
        return None
    if f'"hw:{card},2"' not in capture:
        return None
    if pcm == '1' and 'banana_eq' in play:
        return None
    lines[i] = prefix + '{ type pipewire server "banana-front" playback_node "banana-local" }' + sep + capture
    return '# local path ' + card + ',' + pcm + '\n' + ''.join(lines)


def publish(path, text):
    tmp = path.with_suffix('.new-' + path.name)
    tmp.write_text(text)
    os.replace(tmp, path)


def stop(*_):
    global stopping
    stopping = True


def terminate(children):
    for child in reversed(children):
        if child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=4)
            except sp.TimeoutExpired:
                child.kill()
                child.wait()
    children.clear()


def inspect_server(argv, env, request):
    # pw-dump and wpctl can block for as long as the guest's entire lock
    # deadline. Only cancel these read-only probes, never a device owner.
    if stopping or requested(request):
        return None
    deadline = time.monotonic() + 3
    with sp.Popen(argv, env=env, stdout=sp.PIPE, stderr=sp.DEVNULL) as child:
        try:
            while not stopping and not requested(request):
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise sp.TimeoutExpired(argv, 3)
                try:
                    output, _ = child.communicate(timeout=min(remaining, .05))
                except sp.TimeoutExpired:
                    continue
                return output if child.returncode == 0 else None
        finally:
            if child.poll() is None:
                child.kill()
                child.wait()
    return None


def sink_ready(env, request):
    output = inspect_server(['/usr/bin/pw-dump'], env, request)
    if not output:
        return False
    nodes = [item['info']['props'].get('node.name') for item in json.loads(output)
             if item['type']=='PipeWire:Interface:Node'
             and item['info']['props'].get('media.class')=='Audio/Sink']
    return nodes == [SINK]


def route_snapshot():
    try:
        route = ROUTE.read_text()
    except OSError:
        return '', None
    try:
        cards = Path('/proc/asound/cards').read_text()
    except OSError:
        cards = ''
    return route, client_route(route, cards)


def transition(previous, snapshot, children, failures):
    # An empty child list is not a healthy server. Retry only while clients
    # are muted. Once direct playback is published, leave its owner alone.
    if previous != snapshot:
        return 'change'
    if children:
        return 'stay' if all(c.poll() is None for c in children) else 'restart'
    if snapshot[1] and failures < 2:
        return 'retry'
    return 'stay'


def main():
    if (Path('/etc/banana/board').read_text().strip() != 'duolite' or
            Path('/etc/banana/update-family').read_text().strip() != 'duolite-rgds-v1'):
        return 1
    os.umask(0o077)
    ROOT.mkdir(mode=0o700, exist_ok=True)
    if ROOT.is_symlink() or ROOT.stat().st_uid or ROOT.stat().st_mode & 0o077:
        raise RuntimeError('untrusted runtime directory')
    if OFF.exists():
        return 0
    publish(CLIENT, MUTE)
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    env = dict(PATH='/usr/bin:/bin', HOME=str(ROOT), XDG_RUNTIME_DIR=str(ROOT),
               XDG_STATE_HOME=str(ROOT), PIPEWIRE_RUNTIME_DIR=str(ROOT),
               PIPEWIRE_REMOTE=SERVER,
               PIPEWIRE_CONFIG_DIR='/usr/share/pipewire',
               WIREPLUMBER_CONFIG_DIR='/usr/share/wireplumber',
               WIREPLUMBER_DATA_DIR='/usr/share/wireplumber',
               WIREPLUMBER_MODULE_DIR='/usr/lib/wireplumber-0.5',
               PIPEWIRE_MODULE_DIR='/usr/lib/pipewire-0.3',
               SPA_PLUGIN_DIR='/usr/lib/spa-0.2',
               ALSA_CONFIG_PATH='/usr/share/banana/front-audio/server.conf')
    with audio_lock('direct-request') as request, audio_lock('pcm-owner') as owner:
        return serve(env, request, owner)


def serve(env, request, owner):
    children = []
    current = None
    failures = 0
    ready_since = 0.0
    wake = wake_fd(True)
    try:
        holding = False
        while not stopping:
            if requested(request):
                if holding:
                    READY.unlink(missing_ok=True)
                    publish(CLIENT, MUTE)
                    terminate(children)
                    current = None
                    fcntl.flock(owner, fcntl.LOCK_UN)
                    holding = False
                time.sleep(.025)
                continue
            if not holding:
                if not claim(owner):
                    time.sleep(.025)
                    continue
                holding = True
            snapshot = route_snapshot()
            route, candidate = snapshot
            action = transition(current, snapshot, children, failures)
            if action == 'stay':
                wait_request(wake, .20)
                continue
            if action == 'restart':
                failures = 1 if time.monotonic() - ready_since >= 10 else failures + 1
            if action == 'change':
                failures = 0
            READY.unlink(missing_ok=True)
            if action != 'retry':
                publish(CLIENT, MUTE)
            terminate(children)
            current = snapshot
            if not candidate or failures >= 2:
                publish(CLIENT, route or MUTE)
                continue
            publish(ROOT / 'physical.conf', route)
            try:
                children.append(sp.Popen(['/usr/bin/pipewire', '-c', 'front.conf'], env=env))
                for _ in range(40):
                    if requested(request) or (ROOT / SERVER).is_socket() or stopping or children[0].poll() is not None:
                        break
                    wait_request(wake, .05)
                if stopping:
                    break
                if requested(request):
                    continue
                if children[0].poll() is not None or not (ROOT / SERVER).is_socket():
                    raise RuntimeError('no PipeWire server socket')
                children.append(sp.Popen(['/usr/bin/wireplumber', '--profile=main-embedded'], env=env))
                for _ in range(30):
                    if stopping or requested(request) or any(c.poll() is not None for c in children):
                        break
                    if sink_ready(env, request) and (ROOT / 'banana-front').is_socket():
                        # Wait for session policy before allowing clients.
                        q = inspect_server(['/usr/bin/wpctl', 'inspect', '@DEFAULT_AUDIO_SINK@'],
                                           env, request)
                        if (q and SINK.encode() in q and not stopping and
                                not requested(request) and route_snapshot() == snapshot):
                            ready_since = time.monotonic()
                            publish(CLIENT, candidate)
                            publish(READY, '1\n')
                            break
                    wait_request(wake, .1)
            except (OSError, sp.TimeoutExpired, ValueError, KeyError, RuntimeError) as e:
                print('front audio startup:', e, flush=True)
            if not READY.exists():
                terminate(children)
                if stopping or requested(request) or route_snapshot() != snapshot:
                    current = None
                    continue
                failures += 1
                if failures < 2:
                    wait_request(wake, .20)
                    continue
                publish(CLIENT, route)
                print('front audio: retaining direct route', flush=True)
    finally:
        if wake is not None:
            os.close(wake)
        READY.unlink(missing_ok=True)
        terminate(children)
        publish(CLIENT, ROUTE.read_text() if ROUTE.exists() else '')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

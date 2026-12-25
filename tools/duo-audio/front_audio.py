#!/usr/bin/python3
"""One private playback graph for the Duo Lite UI and inherited game clients."""
import json
import os
from pathlib import Path
import re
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


def sink_ready(env):
    result = sp.run(['/usr/bin/pw-dump'], env=env, capture_output=True, timeout=3)
    if result.returncode:
        return False
    nodes = [item['info']['props'].get('node.name') for item in json.loads(result.stdout)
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
    children = []
    current = None
    failures = 0
    ready_since = 0.0
    try:
        while not stopping:
            snapshot = route_snapshot()
            route, candidate = snapshot
            action = transition(current, snapshot, children, failures)
            if action == 'stay':
                time.sleep(.20)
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
                    if (ROOT / SERVER).is_socket() or stopping or children[0].poll() is not None:
                        break
                    time.sleep(.05)
                if stopping:
                    break
                if children[0].poll() is not None or not (ROOT / SERVER).is_socket():
                    raise RuntimeError('no PipeWire server socket')
                children.append(sp.Popen(['/usr/bin/wireplumber', '--profile=main-embedded'], env=env))
                for _ in range(30):
                    if stopping or any(c.poll() is not None for c in children):
                        break
                    if sink_ready(env) and (ROOT / 'banana-front').is_socket():
                        # Wait for session policy before allowing clients.
                        q = sp.run(['/usr/bin/wpctl', 'inspect', '@DEFAULT_AUDIO_SINK@'],
                                   env=env, capture_output=True, timeout=3)
                        if q.returncode == 0 and SINK.encode() in q.stdout and route_snapshot() == snapshot:
                            ready_since = time.monotonic()
                            publish(CLIENT, candidate)
                            publish(READY, '1\n')
                            break
                    time.sleep(.1)
            except (OSError, sp.TimeoutExpired, ValueError, KeyError, RuntimeError) as e:
                print('front audio startup:', e, flush=True)
            if not READY.exists():
                terminate(children)
                if stopping or route_snapshot() != snapshot:
                    current = None
                    continue
                failures += 1
                if failures < 2:
                    time.sleep(.20)
                    continue
                publish(CLIENT, route)
                print('front audio: retaining direct route', flush=True)
    finally:
        READY.unlink(missing_ok=True)
        terminate(children)
        publish(CLIENT, ROUTE.read_text() if ROUTE.exists() else '')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

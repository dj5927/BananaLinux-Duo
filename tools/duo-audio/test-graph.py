"""Offline QEMU integration test using a trusted root and file-backed ALSA."""
import os, subprocess as sp, time, sys, tempfile
from pathlib import Path
markers = sys.argv[1:] == ['--markers']
if markers:
    from marker_check import check
here = Path.cwd()
src = Path(os.environ['TARGET']).resolve() / 'usr/libexec/banana'
sys.path.insert(0, str(src))
from front_audio import client_route
base = Path(os.environ['TARGET']).resolve()
t = Path(tempfile.mkdtemp(dir=here))
print(t, flush=True)
(t / 'rt').mkdir(mode=448)
(t / 'alsa-server').write_text('pcm.!default { type file slave.pcm { type null } file "' + str(t / 'samples.raw') + '" format "raw" }\n')
route = 'pcm.!default { type asym playback.pcm { type plug slave { pcm "hw:0,0" format S16_LE channels 2 rate 48000 } } capture.pcm { type plug route_policy copy slave { pcm "hw:0,2" format S16_LE channels 1 rate 48000 } } }\nctl.!default { type hw card 0 }\n'
(t / 'alsa-client').write_text(client_route(route, ' 0 [RetroidPocketDu]: sm4250'))
for who, file in [('client', 'alsa-client'), ('server', 'alsa-server')]:
    cfg = (base / 'usr/share/banana/front-audio' / (who + '.conf')).read_text()
    (t / (who + '.conf')).write_text(cfg.replace('/run/banana/front-audio/playback.conf', str(t / 'alsa-client')).replace('/run/banana/front-audio/physical.conf', str(t / 'alsa-server')))
env = dict(
    PATH='/usr/bin:/bin', HOME=str(t), XDG_CONFIG_HOME=str(t), XDG_STATE_HOME=str(t / 'state'), XDG_RUNTIME_DIR=str(t / 'rt'),
    PIPEWIRE_RUNTIME_DIR=str(t / 'rt'),
    PIPEWIRE_REMOTE='banana-front',
    PIPEWIRE_CONFIG_DIR=str(base / 'usr/share/pipewire'),
    PIPEWIRE_MODULE_DIR=str(base / 'usr/lib/pipewire-0.3'), SPA_PLUGIN_DIR=str(base / 'usr/lib/spa-0.2'),
    WIREPLUMBER_CONFIG_DIR=str(base / 'usr/share/wireplumber'),
    WIREPLUMBER_DATA_DIR=str(base / 'usr/share/wireplumber'),
    WIREPLUMBER_MODULE_DIR=str(base / 'usr/lib/wireplumber-0.5'),
    ALSA_PLUGIN_DIR=str(base / 'usr/lib/alsa-lib'), ALSA_CONFIG_PATH=str(t / 'server.conf'),
    DBUS_SESSION_BUS_ADDRESS='unix:path=' + str(t / 'nosession'), DBUS_SYSTEM_BUS_ADDRESS='unix:path=' + str(t / 'nosystem'))

def cmd(b, *a):
    return ['qemu-aarch64', '-L', str(base), '-E', 'LD_LIBRARY_PATH=' + str(base / 'usr/lib') + ':' + str(base / 'lib'), str(base / 'usr/bin' / b), *a]
children = []
import front_audio as a
import threading
from array import array
a.ROOT = t / 'rt'
a.CLIENT = t / 'alsa-client'
a.READY = t / 'ready'
a.ROUTE = t / 'route'
a.ROUTE.write_text(route)
a.route_snapshot = lambda: (route, client_route(route, ' 0 [RetroidPocketDu]: sm4250'))

class Commands:
    TimeoutExpired = sp.TimeoutExpired
    PIPE = sp.PIPE
    DEVNULL = sp.DEVNULL

    @staticmethod
    def Popen(argv, **opts):
        exe = Path(argv[0]).name
        if exe in ('pw-dump', 'wpctl'):
            return sp.Popen(cmd(exe, *argv[1:]), **opts)
        log = (t / (exe + '.log')).open('ab')
        proc = sp.Popen(cmd(exe, *argv[1:]), stdout=log, stderr=log, **opts)
        log.close()
        children.append(proc)
        return proc

    @staticmethod
    def run(argv, **opts):
        return sp.run(cmd(Path(argv[0]).name, *argv[1:]), **opts)
a.sp = Commands

def wait():
    end = time.monotonic() + 18
    while not a.READY.exists():
        if time.monotonic() > end:
            raise TimeoutError('graph')
        time.sleep(0.05)

def play(n):
    e = env.copy()
    a.inherit_front_audio(e, {'ALSA_CONFIG_PATH': '/usr/share/banana/front-audio/client.conf'})
    assert e['PIPEWIRE_REMOTE'] == 'banana-front'
    e.update(ALSA_CONFIG_PATH=str(t / 'client.conf'),
    PIPEWIRE_RUNTIME_DIR=str(t / 'rt'),
    PIPEWIRE_CONFIG_DIR=env['PIPEWIRE_CONFIG_DIR'])
    q = sp.run(cmd(str(here / 'probe'), str(n), *(['--markers'] if markers else [])), env=e, capture_output=True, timeout=10)
    print(n, q.returncode, q.stdout, q.stderr[:220], flush=True)
    assert q.returncode == 0
with a.audio_lock('direct-request') as request, a.audio_lock('pcm-owner') as owner:
    th = threading.Thread(target=a.serve, args=(env, request, owner), daemon=True)
    th.start()
    try:
        wait()
        play(1)
        play(2)
        time.sleep(0.1)
        assert len(children) == 2
        started = time.monotonic()
        with a.direct_pcm():
            print("handoff_ms", round(1000*(time.monotonic()-started), 1), flush=True)
            assert all((p.poll() is not None for p in children))
            assert a.CLIENT.read_text() == a.MUTE
            (t / 'samples.raw').rename(t / 'before.raw')
        wait()
        play(3)
        time.sleep(0.1)
        assert len(children) == 4
    finally:
        a.stopping = True
        th.join(12)
        assert not th.is_alive()
# A graph-wide xrun and a late client are different warnings. Report
# both even if the file sink still contains every expected sample.
for name in ('pipewire', 'wireplumber'):
    lines = (t / (name + '.log')).read_text(errors='replace').splitlines()
    warnings = sum(any(k in line.lower() for k in ('xrun', 'overrun', 'underrun'))
                   for line in lines)
    print(name, 'timing_warning_lines', warnings, flush=True)
for file, levels in [('before.raw', [3000, 6000]), ('samples.raw', [9000])]:
    data = array('h', (t / file).read_bytes())
    for level in levels:
        n = sum((abs(abs(v) - level) < 80 for v in data))
        print(file, level, n)
        if markers:
            print('verified marker frames', check(data, level), flush=True)
            continue
        assert n == 23040
        first = next((i for i, value in enumerate(data) if abs(abs(value) - level) < 80))
        for i in range(23040):
            expected = level if i // 48 % 2 else -level
            assert abs(data[first + i] - expected) <= 80, (level, i)
print('PASS shared -> direct -> shared')

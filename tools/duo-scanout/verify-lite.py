"""Offline consistency checks for an extracted private Lite root, never execute it."""
import hashlib
import json
from pathlib import Path
import re
import stat
import sys


def check(condition, name):
    if not condition:
        raise ValueError(name)


def verify(root):
    def read(name, executable=False):
        path = root / name
        check(path.is_relative_to(root) and path.resolve(strict=True) == path, name)
        st = path.stat()
        check(stat.S_ISREG(st.st_mode) and st.st_uid == st.st_gid == 0 and
              not st.st_mode & 0o022 and st.st_size > 0, name)
        check(not executable or st.st_mode & 0o111, name)
        return path.read_bytes()

    def pin(data, source, pattern, name):
        found = re.findall(pattern, source)
        check(found == [hashlib.sha256(data).hexdigest()], 'pin mismatch: ' + name)

    check(read('etc/banana/board') == b'duolite\n', 'wrong board')
    check(read('etc/banana/update-family') == b'duolite-rgds-v1\n', 'wrong family')
    check(not (root/'etc/banana/update-enabled').exists(), 'unexpected OTA enabled')
    lib = 'usr/lib/banana/'
    scripts = 'usr/libexec/banana/'
    supervisor = read(scripts+'pirry-owner-test-supervisor.py')
    compile(supervisor, 'supervisor', 'exec')
    saturn = read(scripts+'run-pirry-owner-test', True).decode()
    for engine, script, subdir, files in (
            ('saturn', saturn, 'owner-saturn-test/', ['libSDL2-2.0.so.0']),
            ('dreamcast', read(scripts+'run-owner-flycast', True).decode(),
             'owner-easycast-test/', ['libSDL2-2.0.so.0', 'flycast'])):
        check('runtime=/' + lib + subdir[:-1] in script, engine)
        for file in files:
            data = read(lib+subdir+file, file == 'flycast')
            pin(data, script, r'sha256sum "\$runtime/' + re.escape(file) +
                r'"[^\n]*? = ([0-9a-f]{64}) ', engine+'/'+file)
            if engine == 'saturn':
                pin(data, supervisor.decode(), r'RUNTIME/"libSDL2-2\.0\.so\.0":\s*"([a-f0-9]{64})"', file)
    pin(supervisor, saturn, r'sha256sum "\$supervisor"[^\n]*? = ([0-9a-f]{64}) ', 'supervisor')
    engine = read(lib+'owner-saturn-test/yabasanshiro', True)
    check(b'BANANA_SA_PAUSE_FILE' in engine, 'missing pause hook')
    pin(engine, supervisor.decode(), r'RUNTIME/"yabasanshiro",[^\n]*==\s*"([a-f0-9]{64})"', 'Pirry')
    for font in ['Roboto-Regular.ttf', 'Roboto-Bold.ttf', 'entypo.ttf']:
        data = read('usr/share/banana/pirry/fonts/'+font)
        pin(data, saturn, r'([a-f0-9]{64}) "\$fonts/'+re.escape(font)+'"', font)
        pin(data, supervisor.decode(), re.escape(font)+r'"\):\s*"([a-f0-9]{64})"', font)
    gpu = lib+'owner-gpu-test/'
    psp = read(gpu+'ppsspp-owner-manifest.json')
    for name, scope, required, manifest in (
            ('ppsspp', 'duolite-owner-ppsspp-gles-test-v1',
             ['ppsspp/PPSSPPSDL','libSDL3.so.0','ppsspp/assets/ppge_atlas.zim',
              'ppsspp/assets/font_atlas.zim'], json.loads(psp)),
            ('armsx2', 'duolite-owner-armsx2-headless-v1',
             ['armsx2/armsx2-sdl','armsx2/armsx2-presenter','libSDL3.so.0',
              'ppsspp/assets/Roboto_Condensed-Regular.ttf'],
             json.loads(read(gpu+'armsx2-owner-manifest.json')))):
        compile(read(scripts+'run-owner-'+name, True), name, 'exec')
        check(manifest['scope'] == scope, scope)
        if name == 'armsx2':
            check(manifest['depends_on_ppsspp_overlay_manifest_sha256'] ==
                  hashlib.sha256(psp).hexdigest(), 'PSP dependency')
        seen = set()
        for item in manifest['files']:
            rel = item['path']
            check(rel not in seen and not Path(rel).is_absolute() and
                  '..' not in Path(rel).parts and Path(rel).as_posix() == rel, rel)
            seen.add(rel)
            data = read(gpu+rel, rel in required[:1] or rel == 'armsx2/armsx2-presenter')
            check(len(data) == item['bytes'] and hashlib.sha256(data).hexdigest() == item['sha256'], rel)
        check(set(required) <= seen, name)
        print(name, len(seen), 'components')
    duck = lib+'duckstation/owner-test/'
    compile(read(scripts+'run-duckstation-lite-test', True), 'duck', 'exec')
    read(duck+'duckstation-nogui', True)
    read('usr/share/banana/portmaster/gamecontrollerdb-duolite.txt')
    for file in ('fonts/Roboto-Regular.ttf', 'fonts/RobotoMono-Medium.ttf',
                 'fonts/fa-solid-900.ttf', 'fonts/LICENSE.txt', 'images/placeholder.png',
                 'gamecontrollerdb.txt'):
        read(duck+'resources/'+file)
    if (root/'usr/libexec/banana/lite_profile.py').exists() or '--extended' in sys.argv:
        lib = 'usr/libexec/banana/'
        for f in ('lite_profile.py', 'lite_status.py', 'lite_gnw.py'):
            compile(read(lib+f), f, 'exec')
        for f in ('run-owner-ppsspp', 'run-duckstation-lite-test', 'run-owner-flycast'):
            check(b'lite_profile' in read(lib+f, True), f)
        systems = read('etc/banana/systems.conf')
        for section, launcher, engine, marker in (
                ('gameandwatch', 'run-lite-gnw', 'mame-gnw', b'lite_gnw.py'),
                ('scummvm', 'run-scummvm', 'scummvm', b'BANANA_SCUMM_TOUCH_PANEL=1')):
            block = systems.split(('['+section+']').encode())
            check(len(block) == 2 and ('/'+lib+launcher+' %ROM%').encode()
                  in block[1].split(b'\n[')[0], section)
            cmd = read(lib+launcher, True)
            check(marker in cmd and b'duo_top_lease' in cmd, launcher)
            binary = read('usr/bin/'+engine, True)
            check(binary[:6] == b'\x7fELF\x02\x01' and binary[18:20] == b'\xb7\x00', engine)
            if section == 'scummvm':
                check(b'BANANA_RA_CMD' in binary and b'BANANA_SCUMM_TOUCH_PANEL' in binary, engine)
        for item in ('banana/mame-gnw/banana.cfg', 'licenses/mame-gnw/COPYING',
                     'licenses/banana-scummvm/COPYING', 'banana/rnds/fonts/PixelifySans-Medium.ttf'):
            read('usr/share/'+item)
        print('PASS extended Lite front, profiles and two native engines (offline only)')
    print('PASS five Lite launcher dependency checks (offline only)')


if __name__ == '__main__':
    verify(Path(sys.argv[1]).resolve(strict=True))

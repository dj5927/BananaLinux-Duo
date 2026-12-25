"""Verify a trusted, non-bootable SM7750 laboratory root and optional RA overlay."""
from pathlib import Path
import json
import re
import subprocess
import sys


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check(root, overlay=None):
    root = root.resolve(strict=True)
    overlay = overlay.resolve(strict=True) if overlay else None
    require(root != Path('/') and overlay != Path('/') and root != overlay, 'offline roots only')
    scope = root/'etc/banana/sm7750-shared-core-prototype-scope'
    require(scope.read_text().splitlines()[:2] == [
        'owner-private-external-only-shared-core-test-v1', 'physical_tested=false'], 'wrong prototype')
    engines = root/'usr/lib/banana/offline-abi'
    deps = json.loads(Path(__file__).with_name('sa-deps.json').read_text())
    require(json.loads((engines/'loader-only.json').read_text()) == deps, 'dependency receipt')
    require({p.name for p in engines.iterdir() if p.is_dir()} == set(deps), 'engine set')
    for file in ('PPSSPPSDL/assets/lang/ko_KR.ini', 'PPSSPPSDL/assets/compat.ini',
                 'duckstation-nogui/resources/gamedb.json',
                 'armsx2-sdl/resources/shaders/vulkan/present.glsl'):
        path = engines/file
        require(path.is_file() and path.stat().st_size and not path.is_symlink(), file)
    cores = {}
    groups = [(root, 14), (overlay, 7)] if overlay else [(root, 21)]
    for parent, expected in groups:
        items = sorted((parent/'usr/lib/libretro').glob('*_libretro.so'))
        require(len(items) == expected, 'unexpected core count')
        for item in items:
            require(item.name not in cores, 'core collision')
            cores[item.name] = item
    required = {'fbneo', 'dosbox_pure', 'vice_x64sc', 'bluemsx', 'fuse',
                'mupen64plus_next', 'fake08'}
    base = {'banananes', 'fceumm', 'gambatte', 'genesis_plus_gx', 'gpsp', 'kairo98',
            'mednafen_ngp', 'mednafen_pce_fast', 'mednafen_wswan', 'mgba',
            'pcsx_rearmed', 'picodrive', 'snes9x', 'swanstation'}
    require(set(cores) == {k+'_libretro.so' for k in base | required}, 'wrong core set')
    if overlay:
        require({k.removesuffix('_libretro.so') for k, v in cores.items()
                 if v.is_relative_to(overlay)} == required, 'wrong overlay')
    for name, libraries in list(deps.items()) + [(k, []) for k in cores]:
        is_core = name in cores
        folder = engines/name
        binary = cores[name] if is_core else folder/name
        require(not binary.is_symlink() and binary.resolve(strict=True).is_relative_to(
            overlay if overlay and is_core and binary.is_relative_to(overlay) else root), name)
        dirs = [root/'usr/lib', root/'lib']
        if not is_core:
            dirs.insert(0, folder)
        result = subprocess.check_output([
            'qemu-aarch64', '-cpu', 'cortex-a53', '-L', root,
            root/'lib/ld-linux-aarch64.so.1', '--inhibit-cache', '--library-path',
            ':'.join(map(str, dirs)), '--list', binary], text=True, timeout=15,
            env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C'})
        for path in re.findall(r'=> (/\S+)', result):
            require(Path(path).resolve(strict=True).is_relative_to(root), 'foreign lib '+path)
        for lib in libraries:
            require(f'{lib} => {folder/lib} ' in result, 'wrong engine dependency '+lib)
    print('PASS', len(deps), 'engine and', len(cores), 'core dependency lists, offline only')


if __name__ == '__main__':
    check(*map(Path, sys.argv[1:]))

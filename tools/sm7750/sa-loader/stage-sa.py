"""Stage a non-bootable SM7750 SA loader fixture in a fresh directory."""
from pathlib import Path
from importlib import import_module
import json
import sys
import subprocess

sa = import_module('probe-sa')


def stage(base, out, binaries, dest):
    dest.mkdir(mode=0o700)
    expected = json.loads(Path(__file__).with_name('sa-deps.json').read_text())
    if set(expected) != set(sa.NAMES):
        raise ValueError('incomplete SA list')
    for name in sa.NAMES:
        libs = sa.probe(base, out, binaries, name)
        if libs != expected[name]:
            raise ValueError('changed dependencies for ' + name)
        folder = dest/name
        folder.mkdir()
        sa.copy_checked(binaries/name, folder/name, binaries)
        for lib in libs:
            sa.copy_checked(sa.library(out, lib), folder/lib, out)
        paths = ':'.join(map(str, (folder, base/'usr/lib', base/'lib')))
        listing = subprocess.run(
            ['qemu-aarch64', '-cpu', 'cortex-a53', '-L', base,
             base/'lib/ld-linux-aarch64.so.1', '--inhibit-cache',
             '--library-path', paths, '--list', folder/name],
            check=True, capture_output=True, text=True, timeout=15,
            env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C'}).stdout
        for lib in libs:
            if f'{lib} => {folder/lib} ' not in listing:
                raise ValueError('unexpected loader source for ' + lib)
        print(name, 'loader PASS', len(libs))
    (dest/'loader-only.json').write_text(json.dumps(expected, indent=2) + '\n')


if __name__ == '__main__':
    stage(*(Path(arg).resolve() for arg in sys.argv[1:]))

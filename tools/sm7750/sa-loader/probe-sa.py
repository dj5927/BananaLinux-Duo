"""Offline SM7750 loader check. Only use trusted local build outputs."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

NAMES = ('armsx2-sdl', 'PPSSPPSDL', 'bananads', 'duckstation-nogui',
         'flycast_libretro.so', 'gba-ds', 'kyuhachi-x', 'yabasanshiro')


def output(*args):
    return subprocess.check_output(args, text=True)


def copy_checked(src, dst, parent):
    source = src.resolve(strict=True)
    if not source.is_relative_to(parent) or not source.is_file():
        raise ValueError(src.name)
    if not re.search(r'Machine:\s+AArch64', output('readelf', '-h', source)):
        raise ValueError('expected AArch64 ' + src.name)
    dynamic = output('readelf', '-d', source)
    if dst.name not in NAMES:
        if '[' + dst.name + ']' not in dynamic:
            raise ValueError('unexpected SONAME ' + dst.name)
    shutil.copyfile(source, dst)
    dst.chmod(0o700)
    if re.search(r'\((?:RUNPATH|RPATH)\)', dynamic):
        subprocess.run(['patchelf', '--remove-rpath', dst], check=True)
        if re.search(r'\((?:RUNPATH|RPATH)\)', output('readelf', '-d', dst)):
            raise ValueError('unexpected runtime path')


def library(out, lib):
    src = out/'target/usr/lib'/lib
    if lib in ('libSDL3.so.0', 'libSDL3_ttf.so.0'):
        src, = (out/'build').glob('banana-sdl3-*/buildroot-build/' + lib)
    return src


def probe(base, out, binaries, name):
    loader = base/'lib/ld-linux-aarch64.so.1'
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        copy_checked(binaries/name, work/name, binaries)
        extra = work/'extra'
        extra.mkdir()
        libs = ':'.join(map(str, (extra, base/'usr/lib', base/'lib')))
        for _ in range(65):
            proc = subprocess.run(['qemu-aarch64', '-cpu', 'cortex-a53', '-L', base,
                                   loader, '--inhibit-cache', '--library-path', libs,
                                   '--list', work/name], capture_output=True, text=True,
                                  timeout=15, env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C'})
            if not proc.returncode:
                for path in re.findall(r'=> (/\S+)', proc.stdout):
                    if not any(Path(path).resolve().is_relative_to(d) for d in (base, extra)):
                        raise ValueError('outside selected roots ' + path)
                return sorted(p.name for p in extra.iterdir())
            match = re.search(r'loading shared libraries: ([A-Za-z0-9_+.-]+\.so(?:\.\d+)*):', proc.stderr)
            if not match:
                raise RuntimeError(proc.stderr)
            lib = match[1]
            if (extra/lib).exists():
                raise RuntimeError('unresolved ' + lib)
            src = library(out, lib)
            copy_checked(src, extra/lib, out)
        raise RuntimeError('dependency limit')


if __name__ == '__main__':
    base, out, binaries = (Path(a).resolve(strict=True) for a in sys.argv[1:])
    print(json.dumps({name: probe(base, out, binaries, name) for name in NAMES}, indent=2))

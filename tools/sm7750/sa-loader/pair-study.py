"""Host-only interrupted update experiment on a fresh, disposable regular file."""
import hashlib
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

SLOT = 1 << 30
BLOCK = 1 << 20
SCOPE = 'etc/banana/sm7750-shared-core-prototype-scope'


def require(condition, why):
    if not condition:
        raise ValueError(why)


def digest(stream, offset, size, target=None):
    stream.seek(offset)
    h = hashlib.sha256()
    while size:
        chunk = stream.read(min(BLOCK, size))
        require(chunk, 'short read')
        h.update(chunk)
        if target is not None:
            require(target.write(chunk) == len(chunk), 'short write')
        size -= len(chunk)
    return h.digest()


def extract(path, offset, member):
    return subprocess.check_output(['unsquashfs', '-processors', '2', '-offset', str(offset),
                                    '-cat', str(path), member], timeout=60)


def inspect(path):
    require(stat.S_ISREG(path.lstat().st_mode), 'regular input only')
    size = path.stat().st_size
    require(96 <= size <= SLOT and size % 4096 == 0, 'invalid size')
    with path.open('rb') as f:
        require(f.read(4) == b'hsqs', 'expected squashfs')
        f.seek(40)
        used = int.from_bytes(f.read(8), 'little')
        require((used + 4095) // 4096 * 4096 == size, 'unexpected padding')
        checksum = digest(f, 0, size)
    require(extract(path, 0, SCOPE).splitlines()[:2] == [
        b'owner-private-external-only-shared-core-test-v1', b'physical_tested=false'],
        'prototype only')
    return size, checksum


def study(base, candidate, scratch):
    a, old = inspect(base)
    b, new = inspect(candidate)
    require(old != new, 'need distinct versions')
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        path = Path(tmp) / 'p3.test'
        with path.open('x+b') as disk:
            disk.truncate(2 * SLOT)

            def write(source, offset, count):
                disk.seek(offset)
                with source.open('rb') as f:
                    digest(f, 0, count, disk)
                disk.flush()
                os.fsync(disk.fileno())

            write(base, 0, a)
            require(digest(disk, 0, a) == old, 'base copy')
            write(candidate, SLOT, b // 2)
            require(digest(disk, SLOT, b) != new, 'partial candidate accepted')
            require(digest(disk, 0, a) == old, 'base changed on interruption')
            print('PASS interrupted B rejected, A unchanged', flush=True)
            write(candidate, SLOT, b)
        with path.open('rb') as disk:
            require(path.stat().st_size == 2 * SLOT, 'unexpected growth')
            require(digest(disk, SLOT, b) == new, 'candidate copy')
            require(digest(disk, 0, a) == old, 'base changed on retry')
        for offset, source in [(0, base), (SLOT, candidate)]:
            for member in (SCOPE, 'usr/bin/bananafront', 'usr/lib/libretro/swanstation_libretro.so'):
                require(extract(path, offset, member) == extract(source, 0, member), member)
        member = 'usr/lib/libretro/fbneo_libretro.so'
        require(extract(path, SLOT, member) == extract(candidate, 0, member), member)
        print('PASS A and B offset readback, bytes', a, b, 'B free', SLOT-b)


if __name__ == '__main__':
    study(*map(Path, sys.argv[1:]))

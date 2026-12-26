"""Read-only verification of a private SM7750 gzip carrier and both embedded slots."""
import gzip
import hashlib
import io
import json
from pathlib import Path
import stat
import struct
import sys


def require(ok, why):
    if not ok:
        raise ValueError(why)


def consume(stream, size, digest=None, zero=False):
    while size:
        count = min(size, 1 << 20)
        chunk = stream.read(count)
        require(len(chunk) == count, 'short read')
        if zero:
            require(not chunk.strip(b'\0'), 'nonzero slot padding')
        if digest is not None:
            digest.update(chunk)
        size -= count


def slot(stream, pin, capacity):
    length, expected = pin
    require(type(length) is int and 96 <= length <= capacity, 'invalid root size')
    header = stream.read(96)
    require(len(header) == 96 and header[:4] == b'hsqs', 'invalid SquashFS header')
    used, = struct.unpack_from('<Q', header, 40)
    require(96 <= used <= length and length - used < 4096, 'invalid SquashFS length')
    digest = hashlib.sha256(header)
    consume(stream, length - 96, digest)
    require(digest.hexdigest() == expected, 'slot digest mismatch')
    consume(stream, capacity - length, zero=True)


def check(image, receipt):
    require(stat.S_ISREG(image.lstat().st_mode), 'regular file required')
    pins = json.loads(receipt.read_text())
    require(pins['A'][1] != pins['B'][1], 'unexpected identical roots')
    with gzip.open(image, 'rb') as stream:
        mbr = stream.read(512)
        require(mbr[510:] == b'\x55\xaa' and mbr[440:444] == b'14MS', 'wrong shared MBR')
        start, sectors = struct.unpack_from('<II', mbr, 486)
        require((start, sectors) == (3125248, 4194304) and mbr[482] == 0xda, 'wrong p3')
        require(struct.unpack_from('<II', mbr, 502) == (7319552, 4194304), 'wrong p4')
        consume(stream, start*512-512)
        for name in 'AB':
            slot(stream, pins[name], sectors*256)
            print('verified', name, pins[name], flush=True)
        require(stream.tell() == 7319552*512, 'unexpected data offset')
        consume(stream, 4194304*512)
        consume(stream, 33*512, zero=True)
        require(not stream.read(1), 'unexpected trailer')
    print('PASS both roots, padding, data boundary and gzip CRC')


def test():
    root = bytearray(128)
    root[:4] = b'hsqs'
    struct.pack_into('<Q', root, 40, len(root))
    pin = (len(root), hashlib.sha256(root).hexdigest())
    good = root + bytes(128)
    slot(io.BytesIO(good), pin, 256)
    for bad in [good[:-1], good[:-1]+b'x', bytes(256), good[:111]+b'x'+good[112:]]:
        try:
            slot(io.BytesIO(bad), pin, 256)
        except ValueError:
            continue
        raise RuntimeError('accepted invalid fixture')
    print('PASS synthetic valid, truncated, dirty padding, invalid header and changed root')


if __name__ == '__main__':
    test()
    if len(sys.argv) > 1:
        check(Path(sys.argv[1]), Path(sys.argv[2]))

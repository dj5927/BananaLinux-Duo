"""Read Lab120 roots from the compressed carrier independently of build receipts."""
import gzip
import hashlib
from pathlib import Path
import stat
import struct
import sys

PINS = (
    ('A', 436764672, '2ed24b7d961fb472a2e6162646dfc3aa4ad42c16a951ef68d6c0fe53a5ff2a7a'),
    ('B', 417423360, 'efafd8e90b89dc1debe5cbfd99b80becb986988ed18af17f365333a613fcfcb3'),
)
REGION = 1 << 30


def require(condition, label):
    if not condition:
        raise ValueError(label)


def check_regions(stream, pins, region):
    zero = bytes(1 << 20)
    for name, length, expected in pins:
        require(0 < length <= region, name)
        h = hashlib.sha256()
        remaining = length
        while remaining:
            data = stream.read(min(remaining, len(zero)))
            require(data, 'short root ' + name)
            h.update(data)
            remaining -= len(data)
        require(h.hexdigest() == expected, 'wrong root ' + name)
        remaining = region - length
        while remaining:
            n = min(remaining, len(zero))
            require(stream.read(n) == zero[:n], 'invalid padding ' + name)
            remaining -= n


def verify(path, pins=PINS):
    require(stat.S_ISREG(path.lstat().st_mode), 'regular compressed file required')
    with gzip.open(path, 'rb') as stream:
        header = stream.read(512)
        require(header[510:] == b'\x55\xaa', 'MBR')
        start, count = struct.unpack_from('<II', header, 446 + 2 * 16 + 8)
        require((start, count) == (3125248, 4194304), 'system region')
        require(stream.seek(start * 512) == start * 512, 'offset')
        check_regions(stream, pins, REGION)
        require(stream.tell() == 7319552 * 512, 'data boundary')
        while stream.read(1 << 20):
            pass
        require(stream.tell() == 5895111168, 'image length')


if __name__ == '__main__':
    verify(Path(sys.argv[1]))
    print('PASS Lab120 compressed A118/B116 identities, slot padding and gzip CRC')

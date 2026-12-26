"""Read back the Lite root from the gzip stream using GPT partition boundaries."""
import gzip
import hashlib
import json
from pathlib import Path
import stat
import struct
import sys
import zlib


def require(ok, label):
    if not ok:
        raise ValueError(label)


def check(path, root, receipt):
    require(stat.S_ISREG(path.lstat().st_mode), 'image must be a file')
    require(stat.S_ISREG(root.lstat().st_mode), 'root must be a file')
    length = root.stat().st_size
    require(0 < length < 1 << 30, 'root length')
    with gzip.open(path, 'rb') as stream, root.open('rb') as src:
        header = stream.read(1024)[512:]
        require(header[:8] == b'EFI PART', 'GPT signature')
        size, crc = struct.unpack_from('<II', header, 12)
        require(92 <= size <= 512, 'GPT size')
        require(zlib.crc32(header[:16]+bytes(4)+header[20:size]) == crc, 'GPT header CRC')
        start, n, stride, expected = struct.unpack_from('<QIII', header, 72)
        require(start == 2 and 3 <= n <= 256 and stride == 128, 'entry array')
        entries = stream.read(n*stride)
        require(zlib.crc32(entries) == expected, 'entry CRC')
        for k, (first, sectors) in enumerate(((32768,524288),(557056,2097152),(2654208,2097152))):
            require(struct.unpack_from('<QQ',entries,k*stride+32) == (first,first+sectors-1), 'layout')
        require(stream.seek(557056*512) == 557056*512, 'slot start')
        while data := src.read(1 << 20):
            require(stream.read(len(data)) == data, 'root data')
        remaining = (1 << 30) - length
        zero = bytes(1 << 20)
        while remaining:
            count = min(len(zero), remaining)
            require(stream.read(count) == zero[:count], 'padding')
            remaining -= count
        require(stream.tell() == 2654208*512, 'B boundary')
        while stream.read(1 << 20):
            pass
        require(stream.tell() == (struct.unpack_from('<Q', header, 32)[0]+1)*512, 'backup GPT boundary')
    with receipt.open('rb') as f:
        digest = hashlib.file_digest(f, 'sha256').hexdigest()
    require(json.loads(receipt.read_text())['ui'] ==
            'bf9cc00e426b7497333384ed50cebcbe9b8df832ad877bdf1ad67443c692cb12', 'wrong UI')
    print('PASS Lite GPT header, table, compressed A, padding and gzip CRC. Source receipt', digest)


if __name__ == '__main__':
    check(*map(Path, sys.argv[1:]))

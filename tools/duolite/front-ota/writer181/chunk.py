"""Copy one exact extent after the updater's identity and slot checks."""
import os
import stat
import sys

def copy(src, dst, size, index):
    chunk = 16 << 20
    pos = index * chunk
    if not 0 <= pos < size:
        raise ValueError('invalid extent')
    end = min(size, pos + chunk)
    before = os.fstat(src)
    output = os.fstat(dst)
    if not stat.S_ISREG(before.st_mode) or before.st_size != size:
        raise ValueError('source size changed')
    if os.path.samestat(before, output):
        raise ValueError('same input and output')
    if not (stat.S_ISBLK(output.st_mode) or
            (stat.S_ISREG(output.st_mode) and output.st_size >= size)):
        raise ValueError('invalid inactive target')
    while pos < end:
        data = memoryview(os.pread(src, min(end-pos, 1 << 20), pos))
        if not data:
            raise EOFError('short root input')
        while data:
            written = os.pwrite(dst, data, pos)
            if not 0 < written <= len(data):
                raise OSError('short root output')
            pos += written
            data = data[written:]
    os.fsync(dst)
    after = os.fstat(src)
    if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (
            after.st_size, after.st_mtime_ns, after.st_ctime_ns):
        raise ValueError('source changed during copy')

if __name__ == '__main__':
    source, destination, total, part = sys.argv[1:]
    with open(source, 'rb', buffering=0) as inp:
        fd = os.open(destination, os.O_WRONLY)
        try:
            copy(inp.fileno(), fd, int(total), int(part))
        finally:
            os.close(fd)

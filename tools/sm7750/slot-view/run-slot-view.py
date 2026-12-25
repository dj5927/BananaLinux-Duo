"""Test host and ARM64 offline views. Inputs must be trusted local build products."""
import hashlib
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile


def run(files, host, arm):
    with tempfile.TemporaryDirectory(dir='.') as tmp:
        path = Path(tmp)/'fixture'
        args = [path]
        with path.open('xb') as out:
            out.truncate(2 << 30)
            for i, src in enumerate(files):
                info = src.lstat()
                if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= (1 << 30):
                    raise ValueError('expected a bounded regular file')
                out.seek(i << 30)
                with src.open('rb') as stream:
                    args.extend([str(info.st_size), hashlib.file_digest(stream, 'sha256').hexdigest()])
                    stream.seek(0)
                    shutil.copyfileobj(stream, out, 1 << 20)
        if args[2] == args[4]:
            raise ValueError('use distinct A and B')
        for cmd in [[host], ['qemu-aarch64', '-cpu', 'cortex-a53', arm]]:
            subprocess.run(cmd + args, check=True)


if __name__ == '__main__':
    a, b, host, arm = sys.argv[1:]
    run([Path(a), Path(b)], host, arm)

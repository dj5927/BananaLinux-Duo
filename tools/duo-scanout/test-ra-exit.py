"""Run the real Lite exit snippet on synthetic logs with ARM64 BusyBox applets."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import time

root, launcher = [Path(s).resolve() for s in sys.argv[1:]]
script = launcher.read_text()
i = script.index('\n', script.index('duo_exit_stamp child-reaped'))
j = script.index('if [ "$S" -ne 0 ]', i)
snippet = script[i:j].replace('/run/banana/retroarch.log', '"$log"')
shell = '''
set -eu
root=$1
DUO=$2
log=$3
tail() { qemu-aarch64 -L "$root" "$root/bin/busybox" tail "$@"; }
awk() { qemu-aarch64 -L "$root" "$root/bin/busybox" awk "$@"; }
''' + snippet


def execute(path, enabled):
    start = time.monotonic()
    p = subprocess.run(['sh', '-c', shell, 'test', root, str(enabled), path],
                       capture_output=True, check=True, timeout=30)
    assert p.stdout == b''
    return p.stderr, round(1000*(time.monotonic()-start), 1)


def line(n):
    return f'[ALSA] Duo audio drop_ms={n} close_ms=8'.encode()


with tempfile.TemporaryDirectory() as work:
    log = Path(work)/'log'
    assert not execute(log, 1)[0]
    log.write_bytes(b'')
    assert not execute(log, 1)[0]
    log.write_bytes(b'private title '+line(1)+b'\n')
    assert not execute(log, 0)[0]
    assert execute(log, 1)[0] == line(1)+b'\n'
    data = (b'x'*1023+b'\n')*16384
    log.write_bytes(data + b''.join(b'private '+line(n)+b' path\n' for n in range(8)))
    digest = hashlib.sha256(log.read_bytes()).digest()
    received, ms = execute(log, 1)
    assert received == b''.join(line(n)+b'\n' for n in range(4,8)), received[:100]
    assert hashlib.sha256(log.read_bytes()).digest() == digest
    print('16 MiB diagnostic extraction ms', ms, flush=True)
    if 'tail -c 65536' in snippet:
        log.write_bytes(line(7)+b'\n'+b'x'*70000+b'\n')
        assert not execute(log, 1)[0]
        log.write_bytes(line(7)+b'\n'+b'x'*70000+b'\n'+line(8)+b'\n')
        assert execute(log, 1)[0] == line(8)+b'\n'
        print('PASS bounded extraction, recent four, original intact and private text excluded')

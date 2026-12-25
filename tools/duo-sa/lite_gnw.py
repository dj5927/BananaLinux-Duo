"""Lite only. Keep the upper display lease until MAME finishes writing NVRAM."""
import os
from pathlib import Path
import re
import select
import signal
import stat
import subprocess
import sys
import time
from lite_status import report


def menu_available(status):
    mask = re.search(r'^SigCgt:\s*([0-9A-Fa-f]+)$', status, re.M)
    return bool(mask and int(mask[1], 16) & (1 << (signal.SIGUSR1-1)))


def main(args):
    if not args or not re.fullmatch('[0-9A-Za-z_]+', args[0]):
        return 2
    if (Path('/etc/banana/board').read_text() != 'duolite\n' or
            os.getenv('BANANA_RA_CMD') != '/run/banana/retroarch.cmd' or
            os.getenv('SDL_BANANA_PANELS') != 'top' or
            os.getenv('BANANA_TOP') != 'DSI-1'):
        return 69
    lease = int(os.environ['BANANA_DRM_LEASE_FD'])
    if lease < 3:
        return 69
    fd = os.open(os.environ['BANANA_RA_CMD'], os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    if not stat.S_ISFIFO(os.fstat(fd).st_mode):
        os.close(fd)
        return 69
    stop = False

    def request(*_):
        nonlocal stop
        stop = True

    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(sig, request)
    ready = False
    line = b''
    deadline = time.monotonic()+90
    with subprocess.Popen(['/usr/bin/mame-gnw', *args], pass_fds=(lease,)) as child:
        try:
            while child.poll() is None and not stop:
                if not ready:
                    try:
                        status = Path('/proc', str(child.pid), 'status').read_text()
                    except FileNotFoundError:
                        break
                    # The patched SDL event loop installs SIGUSR1 on first poll.
                    # Before that, sending the signal would terminate the process.
                    if menu_available(status):
                        ready = True
                        report('MAME', 'quit,menu')
                    elif time.monotonic() >= deadline:
                        report('Menu startup timeout', phase='failed')
                        break
                if select.select([fd], [], [], .05)[0]:
                    data = os.read(fd, 1024)
                    if not data:
                        break
                    commands = (line+data).split(b'\n')
                    line = commands.pop()
                    if len(line) > 128:
                        break
                    for cmd in commands:
                        if cmd == b'QUIT':
                            stop = True
                            break
                        if ready and cmd == b'MENU_TOGGLE':
                            child.send_signal(signal.SIGUSR1)
        finally:
            os.close(fd)
            if child.poll() is None:
                child.terminate()
                child.wait()
        return child.returncode if ready or stop else 69


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

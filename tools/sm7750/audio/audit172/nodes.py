"""Private SM7750 broker startup. Call only in a dedicated, empty sound directory."""
from contextlib import contextmanager, ExitStack
import os
import stat
import time

def wait_card(audio, root, board, *, now=time.monotonic, sleep=time.sleep):
    # Off the menu thread. Require two identical snapshots before publishing.
    deadline = now() + 2.0
    previous = None
    while now() < deadline:
        try:
            current = audio.discover(root, board)
        except FileNotFoundError:
            current = None
        except ValueError as exc:
            if str(exc) != 'need exactly one on-board ELIZA card':
                raise
            current = None
        if current and current == previous:
            return current
        previous = current
        sleep(min(0.05, max(0, deadline - now())))
    raise TimeoutError('ELIZA playback devices did not stabilize')

class LocalNodes:
    """Session-private /dev/snd, never a host devtmpfs or a shared directory."""
    def __init__(self, directory):
        self.directory = directory
    def __enter__(self):
        self.fd = os.open(self.directory, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            st = os.fstat(self.fd)
            if st.st_uid or st.st_mode & 0o022 or os.listdir(self.fd):
                raise ValueError('need a private empty sound directory')
            return self
        except BaseException:
            os.close(self.fd)
            raise
    def __exit__(self, *args):
        os.close(self.fd)
    def info(self, name):
        return os.stat(name, dir_fd=self.fd, follow_symlinks=False)
    def create(self, name, device):
        os.mknod(name, stat.S_IFCHR | 0o600, device, dir_fd=self.fd)
        return self.info(name)
    def remove(self, name, expected):
        try:
            st = self.info(name)
        except FileNotFoundError:
            return
        if identity(st) != expected:
            raise RuntimeError('device replaced before cleanup')
        os.unlink(name, dir_fd=self.fd)

def identity(st):
    return st.st_dev, st.st_ino, st.st_rdev, st.st_mode

@contextmanager
def playback_nodes(audio, root, board, *, nodes=LocalNodes, inspect=os.lstat, **clock):
    """The caller must stop the broker and close all audio handles before leaving."""
    entries = wait_card(audio, root, board, **clock)
    if set(entries) != {'control','speaker','headphones'}:
        raise ValueError('unexpected endpoints')
    directory = root/'dev/snd'
    with nodes(directory) as fs, ExitStack() as cleanup:
        created = {}
        for key in ('control','speaker','headphones'):
            name, device = entries[key]
            st = fs.create(name, device)
            created[name] = identity(st)
            cleanup.callback(fs.remove, name, created[name])
            if not stat.S_ISCHR(st.st_mode) or stat.S_IMODE(st.st_mode)!=0o600 or st.st_rdev!=device:
                raise ValueError('device metadata mismatch')
        plan = audio.plan(root, board, inspect=inspect)
        for key, (name, device) in entries.items():
            if identity(inspect(directory/name)) != created[name]:
                raise RuntimeError('device replaced during startup')
            actual = plan[key]
            if (actual['name'], os.makedev(actual['major'],actual['minor'])) != (name,device):
                raise ValueError('card changed before playback')
        yield plan

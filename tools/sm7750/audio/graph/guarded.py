"""Verify an owned Linux audio child's active output around gain changes."""
from pathlib import Path
import os
import stat
from level import Level


def writer_check(child, pinned, validate):
    """Only for a supervisor's own Popen child. pinned stays owned by playback_node."""
    expected = os.fstat(pinned)
    proc = Path('/proc') / str(child.pid)

    def check():
        if child.poll() is not None:
            raise RuntimeError("audio child exited")
        writers = []
        for path in (proc/'fd').iterdir():
            try:
                ref = os.open(path, os.O_PATH | os.O_CLOEXEC)
            except FileNotFoundError:
                continue  # unrelated short-lived pipe/socket
            try:
                info = os.fstat(ref)
                if not os.path.samestat(expected, info):
                    if stat.S_ISCHR(info.st_mode) and os.major(info.st_rdev) == 116:
                        raise ValueError("unexpected ALSA descriptor")
                    continue
                validate(ref)
                lines = (proc/'fdinfo'/path.name).read_text().splitlines()
                flags, = [int(s.split()[1], 8) for s in lines if s.startswith("flags:")]
                if flags & os.O_PATH or (flags & os.O_ACCMODE) not in (os.O_RDWR, os.O_WRONLY):
                    raise ValueError("expected writable audio stream")
                if not os.path.samestat(info, path.stat()):
                    raise ValueError("audio descriptor changed")
                writers.append(path.name)
            finally:
                os.close(ref)
        if len(writers) != 1 or child.poll() is not None:
            raise ValueError("expected one live playback stream")
        validate(pinned)
    return check


class GuardedLevel:
    """Use one fresh muted graph per route. A failed transition retires the child."""
    def __init__(self, invoke, check, retire):
        self.retired = False
        self.retire = retire

        def guarded(op, *args):
            if op == 'set-mute' and args == ('1',):
                return invoke(op, *args)  # always attempt emergency mute
            check()
            result = invoke(op, *args)
            check()
            return result

        try:
            self.level = Level(guarded)
        except Exception:
            self.close()
            raise

    def close(self):
        if not self.retired:
            self.retired = True
            self.retire()

    def command(self, action, amount=None):
        if self.retired:
            raise RuntimeError("audio route retired")
        try:
            return self.level.command(action, amount)
        except Exception:
            self.close()
            raise


def open_level(child, pinned, validate, invoke, retire):
    """Attach to a ready, muted server inside playback_config's lifetime."""
    try:
        check = writer_check(child, pinned, validate)
    except Exception:
        retire()
        raise
    return GuardedLevel(invoke, check, retire)

#!/usr/bin/python3
"""Shared cooperative PS1 first-slot raw-card lock; no save or state writes.

Keep an open file description in the existing launch wrapper through child
exit and journal recovery. Never unlink/truncate the lock. Native standalone
must hold the identical lock before snapshotting or committing its raw card.
"""
import fcntl
import os
import stat
import sys
from pathlib import Path

LOCK = ".banana-psx-save.lock"
GBA_LOCK = ".gbads-native.lock"
LOCK_NAMES = {LOCK, GBA_LOCK}
FD_ENV = "BANANA_PSX_SAVE_LOCK_FD"
LAUNCHER = "/usr/libexec/banana/run-retroarch"
CORES = {"pcsx_rearmed", "swanstation"}
MIN_FD = 64  # existing shell wrapper owns FD 3/4 for command/reply pipes

def need(ok, message):
    if not ok:
        raise ValueError(message)

def open_dir(path):
    path = Path(path)
    need(path.is_absolute() and ".." not in path.parts, "unsafe lock directory")
    fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        for part in path.parts[1:]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
            os.close(fd)
            fd = child
        return fd
    except BaseException:
        os.close(fd)
        raise

def lock_identity(fd):
    s = os.fstat(fd)
    need(stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and s.st_size == 0, "unsafe shared save lock")
    return (s.st_dev, s.st_ino)

def acquire(directory, name=LOCK):
    need(name in LOCK_NAMES, "unknown shared save lock")
    d = open_dir(directory)
    try:
        fd = os.open(name, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK,
                     0o600, dir_fd=d)
        try:
            lock_identity(fd)
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            # Do not accept a renamed/replaced path between open and flock.
            check = os.stat(name, dir_fd=d, follow_symlinks=False)
            need((check.st_dev, check.st_ino) == lock_identity(fd), "shared save lock changed")
            held = fcntl.fcntl(fd, fcntl.F_DUPFD_CLOEXEC, MIN_FD)
            try:
                os.set_inheritable(held, True)
                return held
            except BaseException:
                os.close(held)
                raise
        finally:
            os.close(fd)
    finally:
        os.close(d)

def verify(directory, fd, name=LOCK):
    need(name in LOCK_NAMES, "unknown shared save lock")
    need(isinstance(fd, int) and fd >= MIN_FD, "invalid shared save lock FD")
    d = open_dir(directory)
    try:
        found = os.stat(name, dir_fd=d, follow_symlinks=False)
        need(stat.S_ISREG(found.st_mode) and found.st_nlink == 1 and found.st_size == 0 and
             (found.st_dev, found.st_ino) == lock_identity(fd), "shared save FD differs from canonical lock")
        # flock is tied to the open file description. Re-locking the inherited
        # description is harmless; a separate conflicting description fails.
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    finally:
        os.close(d)

def cli():
    need(Path("/etc/banana/board").read_text().strip() == "duolite", "unadmitted PS1 model")
    need(os.environ.get("BANANA_SYSTEM") == "psx", "wrong PS1 system route")
    directory = Path("/data/saves/psx")
    args = sys.argv[1:]
    if args == ["verify"]:
        v = os.environ.get(FD_ENV, "")
        need(v.isascii() and v.isdecimal() and len(v) <= 10, "missing inherited PS1 lock FD")
        verify(directory, int(v))
        return
    need(len(args) == 4 and args[0] == "acquire" and args[1] == LAUNCHER and args[2] in CORES,
         "wrong PS1 lock launch arguments")
    need(FD_ENV not in os.environ, "recursive PS1 lock acquisition")
    fd = acquire(directory)
    try:
        os.environ[FD_ENV] = str(fd)
        os.execv(LAUNCHER, args[1:])
    finally:
        os.close(fd)

if __name__ == "__main__":
    try:
        cli()
    except (OSError, ValueError) as e:
        print("PS1 shared storage busy or unsafe: " + str(e), file=sys.stderr)
        sys.exit(69)

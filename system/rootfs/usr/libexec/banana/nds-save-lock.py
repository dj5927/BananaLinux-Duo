#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Duo Lite native NDS pilot lock. Never convert or change save data."""
import fcntl
import os
from pathlib import Path
import stat
import sys

LOCK = ".banana-nds-write.lock"
RECOVERY = (".bds-next.tmp", ".bds-recovery.raw", ".bds-recovery.meta")
ROOT = Path("/data/saves/nds")
LAUNCHERS = {"run-nds", "run-bananads", "run-drastic", "run-nanods", "nds-saves"}

def open_directory(root):
    if not root.is_absolute() or ".." in root.parts:
        raise ValueError("invalid save directory")
    d = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        for number, name in enumerate(root.parts[1:],1):
            if number >= len(root.parts)-2:
                try:
                    os.mkdir(name, 0o755, dir_fd=d)
                except FileExistsError:
                    pass
            nd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=d)
            os.close(d)
            d = nd
        return d
    except BaseException:
        os.close(d)
        raise

def check_recovery(d, rom):
    base = Path(rom).stem
    if not base or base.startswith(".") or "\n" in base or "\r" in base:
        raise ValueError("invalid ROM save identity")
    for n in (*RECOVERY, base + ".sav.tmp"):
        try:
            os.stat(n, dir_fd=d, follow_symlinks=False)
        except FileNotFoundError:
            continue
        raise RuntimeError("recovery pending, keep all save files: " + n)

def validate(d, fd, rom):
    a = os.fstat(fd)
    b = os.stat(LOCK, dir_fd=d, follow_symlinks=False)
    if not stat.S_ISREG(a.st_mode) or a.st_nlink != 1 or (a.st_dev, a.st_ino) != (b.st_dev, b.st_ino):
        raise RuntimeError("invalid inherited NDS lock")
    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    check_recovery(d, rom)

def acquire(root, rom, inherited=None):
    d = open_directory(root)
    fd = inherited
    try:
        if fd is None:
            fd = os.open(LOCK, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
                         0o600, dir_fd=d)
        if fd < 3:
            raise RuntimeError("invalid lock descriptor")
        validate(d, fd, rom)
        return fd
    except BaseException:
        if inherited is None and fd is not None:
            os.close(fd)
        raise
    finally:
        os.close(d)

def main():
    # This helper is invoked only on the qualified-pilot board gate; it is
    # not an alternative admission path and never chooses a ROM/engine.
    if len(sys.argv) < 3 or os.environ.get("BANANA_ROOT", "/data") != "/data" or not os.path.ismount("/data"):
        return 2
    script, rom = sys.argv[1:3]
    try:
        prior = os.environ.get("BANANA_NDS_LOCK_FD")
        fd = acquire(ROOT, rom, int(prior) if prior is not None else None)
        if script == "--check":
            if prior is None:
                raise RuntimeError("no inherited lock")
            return 0
        if Path(script).parent != Path("/usr/libexec/banana") or Path(script).name not in LAUNCHERS:
            raise RuntimeError("invalid NDS launcher")
        os.set_inheritable(fd, True)
        os.environ["BANANA_NDS_LOCK_FD"] = str(fd)
        os.execv(script, sys.argv[1:])
    except (OSError, RuntimeError, ValueError) as e:
        print("NDS save lock: " + str(e), file=sys.stderr)
        return 42

if __name__ == "__main__":
    sys.exit(main())

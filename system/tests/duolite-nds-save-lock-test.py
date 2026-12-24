#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile

helper = Path(__file__).resolve().parents[1] / "rootfs/usr/libexec/banana/nds-save-lock.py"
def load():
    spec = importlib.util.spec_from_file_location("lock_fixture", helper)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
lock = load()
if len(sys.argv)>1:
    action,root=sys.argv[1:3]
    try:
        fd=lock.acquire(Path(root),"/roms/nds/Other.zip",int(sys.argv[3]) if action=="inherit" else None)
    except (OSError,RuntimeError,ValueError):
        sys.exit(42)
    if action!="inherit":
        os.close(fd)
    sys.exit(0)

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)/"saves/nds"
    rom="/roms/nds/Game.nds"
    fd=lock.acquire(root,rom)
    (root/"Game.sav").write_bytes(b"A"*512)
    # A separate process and even a different basename cannot enter the
    # common converter; inherited description survives exec, same inode.
    args=[sys.executable,"-B",__file__]
    assert subprocess.run([*args,"compete",str(root)]).returncode==42
    assert subprocess.run([*args,"inherit",str(root),str(fd)],pass_fds=(fd,)).returncode==0
    assert subprocess.run([*args,"inherit",str(root),str(fd)]).returncode==42
    os.close(fd)
    # Recovery prevents converter and other engine starts before any mutation.
    (root/lock.RECOVERY[1]).write_bytes(b"A"*512)
    assert subprocess.run([*args,"compete",str(root)]).returncode==42
    assert (root/"Game.sav").read_bytes()==b"A"*512
    (root/lock.RECOVERY[1]).unlink()
    assert subprocess.run([*args,"compete",str(root)]).returncode==0
    # Existing lock symlink may not be followed.
    (root/lock.LOCK).unlink()
    (root/lock.LOCK).symlink_to(root/"Game.sav")
    assert subprocess.run([*args,"compete",str(root)]).returncode==42
print("NDS lock: competing process, inherited exec, missing fd, recovery, symlink and no save changes passed")

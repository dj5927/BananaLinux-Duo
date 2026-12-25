#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Exact SM7750 vendored zlib1.2.12 CMake4 compatibility; no runtime."""
import hashlib
from pathlib import Path
import os
import stat
import sys
import tempfile

REL=Path("src/third-party/zlib/CMakeLists.txt")
BEFORE="196e9e8c4902d8ac00265469f6bf4a3b0ca4ece44315ece4e8488820461e20f0"
AFTER="b88150a07295f8ce517106007f43b299a5a0bbbcaa2c771449a06090ed72a0e8"
OLD=b"cmake_minimum_required(VERSION 2.4.4)"
NEW=b"cmake_minimum_required(VERSION 2.4.4...3.5)"

def require(ok,why):
    if not ok:raise ValueError(why)
def digest(x):return hashlib.sha256(x).hexdigest()
def rewrite(raw):
    require(digest(raw)==BEFORE and raw.startswith(OLD+b"\n") and raw.count(OLD)==1,
            "unreviewed vendored zlib CMakeLists")
    data=raw.replace(OLD,NEW,1)
    require(digest(data)==AFTER and data.replace(NEW,OLD,1)==raw,"unexpected policy-only change")
    return data

def identity(s):
    return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)

def patch(root):
    root=Path(root).absolute()
    require(root.is_dir() and root.resolve(strict=True)==root,"noncanonical package root")
    p=root/REL
    s=p.lstat()
    require(p.resolve(strict=True)==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1,
            "vendored CMakeLists must be ordinary one-link file")
    raw=p.read_bytes()
    data=rewrite(raw)
    with tempfile.NamedTemporaryFile(dir=p.parent,prefix=".zlib-policy-",delete=False) as f:
        tmp=Path(f.name);f.write(data)
    try:
        tmp.chmod(stat.S_IMODE(s.st_mode))
        require(identity(p.lstat())==identity(s) and p.read_bytes()==raw and identity(p.lstat())==identity(s),
                "input changed during exact rewrite")
        os.replace(tmp,p)
    finally:tmp.unlink(missing_ok=True)
    require(digest(p.read_bytes())==AFTER,"patched bytes changed")
    print("Exact vendored zlib CMake policy-only correction:",AFTER)

if __name__=="__main__":
    if len(sys.argv)!=2:raise SystemExit("one exact package source root required")
    patch(sys.argv[1])

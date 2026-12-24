#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
import hashlib
import importlib.util
import os
from pathlib import Path
import tempfile
import sys
lib=Path(__file__).resolve().parents[1]/"rootfs/usr/libexec/banana"
sys.path.insert(0,str(lib))
spec=importlib.util.spec_from_file_location("saturn",lib/"saturn-supervisor.py")
s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
with tempfile.TemporaryDirectory() as tmp:
    data=Path(tmp);saves=data/"saves/saturn";saves.mkdir(parents=True)
    backup=saves/"backup.bin"
    prior=data/"states/saturn";prior.mkdir(parents=True)
    legacy=prior/"old-game.yss";legacy.write_bytes(b"preserve")
    def reject():
        try:s.lite_storage(data)
        except (ValueError,OSError):return
        raise AssertionError("unsafe backup admitted")
    backup.write_bytes(b"original 64KiB or other engine")
    reject();assert backup.read_bytes()==b"original 64KiB or other engine"
    backup.unlink();backup.symlink_to(legacy);reject();assert legacy.read_bytes()==b"preserve"
    backup.unlink()
    with backup.open("wb") as f: f.truncate(s.PIRRY_BACKUP_BYTES)
    reject();assert backup.stat().st_size==s.PIRRY_BACKUP_BYTES
    with backup.open("r+b") as f: f.write(s.PIRRY_BACKUP_HEADER)
    before=hashlib.sha256(backup.read_bytes()).digest()
    rom=data/"한글 새턴.iso";rom.touch()
    env,args=s.prepare(data,data/"run",rom,"saturn/한글 새턴.iso",lite=True)
    assert env["BANANA_SATURN_BACKUP"]==str(backup)
    assert env["SDL_VIDEO_EGL_DRIVER"]=="libEGL.so.1"
    assert env["SDL_VIDEO_GL_DRIVER"]=="libGLESv2.so.2"
    assert env["BANANA_SATURN_LITE_NATIVE"]=="1"
    assert hashlib.sha256(backup.read_bytes()).digest()==before and legacy.read_bytes()==b"preserve"
    assert (prior/"pirry-lite").is_dir()
print("PASS actual Pirry storage preflight: exact 8MiB backup/128-byte header, rejects invalid/link, original states and bytes preserved")

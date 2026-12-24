#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Actual ELF, target/host and external-font safety proof, no runtime."""
import hashlib,subprocess,re,sys
from pathlib import Path
root=Path(sys.argv[1]).resolve();readelf=Path(sys.argv[2]).resolve()
b=root/'banana-build';f=b/'src/retro_arena/yabasanshiro'
def eh(p):
 with p.open('rb') as fp:h=fp.read(20)
 assert h[:6]==b'\x7fELF\x02\x01'
 return h[18:20]
assert eh(f)==b'\xb7\x00'
dyn=subprocess.check_output([str(readelf),'-dW',str(f)],text=True)
assert 'libSDL2-2.0.so.0' in dyn and 'libGLESv2.so.2' in dyn
assert not re.search(r'RPATH|RUNPATH|NEEDED.*(?:mali|vulkan)',dyn,re.I)
native=list(b.rglob('dynalib_arm64.s.o'));assert len(native)==1 and eh(native[0])==b'\xb7\x00'
host=b/'src/musashi/m68kmake';assert eh(host)==b'\x3e\x00', 'host generator not x86-64 runner native'
assert not any(p.is_file() for p in root.rglob('*.ttf'))
assert not any(p.is_file() for p in root.rglob('nanogui_resources.cpp'))
assert 'if (banana_compile_only) return 78;' in (root/'yabause/src/retro_arena/main.cpp').read_text()
print('PASS native ARM64 Pirry no RPATH, host generator x86-64, external fonts only',f.stat().st_size,hashlib.file_digest(f.open('rb'),'sha256').hexdigest())

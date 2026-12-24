#!/usr/bin/env python3
"""Static ELF provenance witness only. Never preload or execute the library."""
import pathlib, re, struct, subprocess, sys, hashlib
if not __debug__: raise SystemExit("verification requires assertions enabled")
p=pathlib.Path(sys.argv[1]); tool=sys.argv[2]; b=p.read_bytes()
assert b[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<HH',b,16)==(3,183), 'not AArch64 ELF shared object'
def show(*args): return subprocess.check_output([tool,*args,str(p)],text=True)
d=show('-d'); assert '(RPATH)' not in d and '(RUNPATH)' not in d
needed=set(re.findall(r'\(NEEDED\).*?\[(.*?)\]',d))
assert 'libdrm.so.2' in needed and needed <= {'libdrm.so.2','libc.so.6','libm.so.6','libgcc_s.so.1','libpthread.so.0','libdl.so.2'},needed
s=show('-W','--dyn-syms'); names=('SDL_PollEvent','SDL_PauseAudio','SDL_OpenAudio','SDL_LockTexture','SDL_UnlockTexture','SDL_UpdateTexture','SDL_RenderCopy','SDL_RenderPresent')
for name in names:
    matches=[line for line in s.splitlines() if re.search(r'\b'+name+r'(?:@@?\S+)?$',line)]
    assert matches and any(' UND ' not in line for line in matches),name
print('Static AArch64 companion ABI witness:',hashlib.sha256(b).hexdigest(),sorted(needed),len(names),'symbols; no runtime execution')

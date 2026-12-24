#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Check actual build-only core, exact object inventory and forbidden assets."""
import hashlib,json,re,subprocess,sys
from pathlib import Path
stage=Path(sys.argv[1]).resolve();readelf=Path(sys.argv[2]).resolve()
pkg=Path(__file__).resolve().parent
objects={p.relative_to(stage).as_posix() for p in stage.rglob('*.o')}
assert objects==set((pkg/'object-lock.txt').read_text().splitlines()),'native object inventory changed'
used=set()
for name in objects:
 p=stage/name
 assert not any(q in name for q in ('/modem/','/bba/','/xbrz/','/rend/vulkan/'))
 df=p.with_suffix('.d')
 assert df.is_file(),f'missing native compiler dependencies: {name}'
 line=df.read_text().replace('\\\n',' ').splitlines()[0]
 tgt,inputs=line.split(':',1)
 assert tgt.removeprefix('./')==name and '\\' not in inputs,(name,tgt)
 for item in inputs.split():
  source=(stage/item).resolve()
  assert source.is_relative_to(stage) and source.is_file(),item
  used.add(source.relative_to(stage).as_posix())
 elf=p.open('rb').read(20);assert elf[:6]==b'\x7fELF\x02\x01' and elf[18:20]==b'\xb7\x00'
assert json.loads((stage/'banana-source-selection.json').read_text())==json.loads((pkg/'selected-source-lock.json').read_text())
assert not any((stage/root).exists() for root in ('core/hw/modem/modem_regs.h','core/hw/naomi/naomi_roms_eeprom.h','WorkDir'))
assert 'if (banana_compile_only)' in (stage/'core/libretro/libretro.cpp').read_text()
f=stage/'flycast_libretro.so';h=f.open('rb').read(20);assert h[:6]==b'\x7fELF\x02\x01' and h[18:20]==b'\xb7\x00'
d=subprocess.check_output([str(readelf),'-dW',str(f)],text=True)
assert 'libGLESv2.so.2' in d and not re.search(r'RPATH|RUNPATH|NEEDED.*(?:mali|vulkan)',d,re.I)
syms=subprocess.check_output([str(readelf),'--dyn-syms','-W',str(f)],text=True)
for n in ('retro_api_version','retro_load_game','retro_run','retro_init','retro_deinit'):
 assert re.search(r'\b'+n+r'\b',syms)
(stage/'banana-used-source.sha256').write_text(''.join(f'{hashlib.file_digest((stage/n).open("rb"),"sha256").hexdigest()}  {n}\n' for n in sorted(used)))
print('PASS actual local compiler dependency closure',len(used))
print('PASS actual AArch64 compile-only',len(objects),'objects',f.stat().st_size,hashlib.file_digest(f.open('rb'),'sha256').hexdigest())

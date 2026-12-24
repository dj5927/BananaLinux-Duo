#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Select source text only, apply exact existing Dreamcast fixes, omit modem/arcade payload."""
import hashlib,json,os,re,runpy,shutil,subprocess,sys,tarfile
from pathlib import Path,PurePosixPath
from unittest.mock import patch
pin='603814c9f73b773c455d9a497f389d2f93a257fd'
archive=Path(sys.argv[1]).resolve();src=Path(sys.argv[2]).resolve()
external=Path(sys.argv[3]).resolve(); board=external/'board/duolite/rocknix-dc-saturn'
assert hashlib.file_digest(archive.open('rb'),'sha256').hexdigest()=='8aa94bdd669bab05a10ff03c8a977eccd41a30063271da3f81a7a50b1a72f4ca'
src.mkdir(parents=True,exist_ok=True)
assert all(x.name=='.stamp_downloaded' and x.is_file() and not x.is_symlink() for x in src.iterdir()), 'stale source stage'
prefix='flycast-'+pin
hidden={
 'core/hw/maple/maple_devs.cpp','core/hw/naomi/naomi_roms_eeprom.h','core/reios/font.h'}
staged={};selected={}
text_ext={'.h','.hpp','.c','.cpp','.cc','.s','.S','.asm','.inc','.inl','.mk','.in','.txt','.md','.py','.cmake','.sh','.cfg','.cl','.vert','.frag'}
top={'LICENSE','Makefile','Makefile.common','link.T'}
omit=('core/deps/glslang/','core/deps/khronos/vulkan/','core/rend/vulkan/','core/deps/xbrz/')
with tarfile.open(archive) as t:
 for m in t:
  pp=PurePosixPath(m.name)
  assert not pp.is_absolute() and '..' not in pp.parts and pp.parts[0]==prefix
  if len(pp.parts)==1 or not m.isfile():continue
  p='/'.join(pp.parts[1:]);base=pp.name
  if p.startswith(omit) or p in ('core/hw/modem/modem_regs.h','core/hw/modem/modem.cpp','core/hw/modem/dns.cpp'):continue
  if p not in top and (not p.startswith('core/') or (pp.suffix not in text_ext and not re.match(r'^(LICENSE|COPYING|COPYRIGHT|README|Makefile|CMakeLists)',base,re.I))):continue
  b=t.extractfile(m).read()
  if b'\0' in b:raise ValueError('Not source text: '+p)
  selected[p]=hashlib.sha256(b).hexdigest()
  loc=src/p;loc.parent.mkdir(parents=True,exist_ok=True)
  if p in hidden:staged[loc]=b;continue
  loc.write_bytes(b)
assert set(str(p.relative_to(src)) for p in staged)==hidden
assert selected==json.loads((Path(__file__).resolve().parent/'selected-source-lock.json').read_text()), 'selected source lock changed'
for patchfile in sorted((external/'package/libretro-flycast2021').glob('[0-9][0-9]-*.patch')):
 subprocess.run(['patch','-d',str(src),'-p1','--fuzz=0','--batch','--forward'],input=patchfile.read_bytes(),check=True)
m=src/'Makefile';s=m.read_text();s=re.sub(r'^(LDFLAGS|CFLAGS|CXXFLAGS)\s*:=\s*$', '', s,flags=re.M);assert s.count('GIT_VERSION := " $(shell git rev-parse --short HEAD || echo unknown)"')==1
s=s.replace('GIT_VERSION := " $(shell git rev-parse --short HEAD || echo unknown)"','GIT_VERSION := " 603814c"')
m.write_text(s)
p=src/'core/libretro/libretro_core_option_defines.h';s=p.read_text();assert s.count('define CORE_OPTION_NAME "reicast"')==1;p.write_text(s.replace('define CORE_OPTION_NAME "reicast"','define CORE_OPTION_NAME "flycast2021"'))
shutil.copyfile(board/'banana-blank-vmu.h',src/'core/hw/maple/banana-blank-vmu.h')
# Existing verified transformations get only exact source bytes in memory;
# raw old embedded arrays are never written into the selected source tree.
old_bytes=Path.read_bytes;old_text=Path.read_text;old_write=Path.write_text;old_unlink=Path.unlink
def read_bytes(p): return staged[p] if p in staged else old_bytes(p)
def read_text(p,*a,**kw):return staged[p].decode('utf-8').replace('\r\n','\n') if p in staged else old_text(p,*a,**kw)
def write_text(p,*a,**kw):
 if p in staged:staged.pop(p)
 return old_write(p,*a,**kw)
def unlink(p,*a,**kw):
 if p in staged:staged.pop(p);return
 return old_unlink(p,*a,**kw)
with patch.object(Path,'read_bytes',read_bytes),patch.object(Path,'read_text',read_text),patch.object(Path,'write_text',write_text),patch.object(Path,'unlink',unlink):
 for tool in ('blank-vmu','neep','dreamcast-only'):
  sys.argv=[str(board/('prepare-flycast2021-'+tool+'.py')),str(src)]
  runpy.run_path(sys.argv[0],run_name='__main__')
assert not staged
# Never build actual runtime in this qualification target.
p=src/'core/libretro/libretro.cpp';s=p.read_text()
key='bool retro_load_game(const struct retro_game_info *game)\n{'
if s.count(key)!=1:raise ValueError('Runtime refusal insertion changed')
s=s.replace(key,key+'\n   volatile bool banana_compile_only = true;\n   if (banana_compile_only) { (void)game; return false; }',1);p.write_text(s)
for fname in ('CDIrip-author-copyright.txt','GLM-0.9.9.5-MIT.txt','LGPL-2.1.txt'):
 dest=src/'core/deps/banana-notices'/fname;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(board/'flycast-notices'/fname,dest)
assert not any((src/f).exists() for f in ['core/hw/modem/modem_regs.h','core/hw/modem/modem.cpp','core/hw/modem/dns.cpp','core/hw/naomi/naomi_roms_eeprom.h','WorkDir'])
(src/'banana-source-selection.json').write_text(json.dumps(selected,sort_keys=True,indent=2)+'\n')
print('PASS selected source text',len(selected),'source blobs; runtime denied')

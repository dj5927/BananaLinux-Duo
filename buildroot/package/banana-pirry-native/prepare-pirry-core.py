#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Select exact old Pirry text, omit bundled binaries/fonts and patch known RGDS source."""
import hashlib,json,re,subprocess,sys,tarfile
from pathlib import Path,PurePosixPath
pin='4b7b7721ad9de6039281390762372f364a1f30a6'
archive=Path(sys.argv[1]).resolve();src=Path(sys.argv[2]).resolve();repo=Path(sys.argv[3]).resolve()
sm_selected = len(sys.argv)==5 and sys.argv[4]=='--sm-selected-source-only'
assert len(sys.argv)==4 or sm_selected, 'unexpected source extraction mode'
expected_archive = ('bc20a68101afe4f4aae1fbbcf25d89cd13383c9900edec00837b92e43d89642b' if sm_selected else
                    'a63c3e4a9dd76fabb84911fce0332a3940d8089db893b7ebc6e02cc5c2b34095')
assert hashlib.file_digest(archive.open('rb'),'sha256').hexdigest()==expected_archive
lock=Path(__file__).resolve().parent/'pirry-source-lock.json'
locked=json.loads(lock.read_text())
if sm_selected:
 assert archive.name=='pirry-'+pin+'-selected-source.tar' and archive.stat().st_size==20162560 and len(locked)==929
src.mkdir(parents=True,exist_ok=True)
assert all(x.name=='.stamp_downloaded' and x.is_file() and not x.is_symlink() for x in src.iterdir()), 'stale source stage'
prefix='yabasanshiro-pirry-'+pin
text_ext={'.h','.hpp','.c','.cpp','.cc','.s','.S','.asm','.inc','.inl','.mk','.in','.txt','.md','.py','.cmake','.sh','.cfg','.vert','.frag','.m','.mm'}
selected={}
sm_order=[]
with tarfile.open(archive) as z:
 for m in z:
  q=PurePosixPath(m.name);assert not q.is_absolute() and '..' not in q.parts and q.parts[0]==prefix
  if sm_selected:
   p='/'.join(q.parts[1:])
   assert m.isfile() and p in locked and p not in selected and not m.issym() and not m.islnk()
   assert m.mode==0o644 and m.mtime==m.uid==m.gid==0 and not m.uname and not m.gname
   sm_order.append(p)
  if len(q.parts)==1 or not m.isfile():continue
  p='/'.join(q.parts[1:]);n=q.name
  # The shared VDP2 core unconditionally includes this one GPL text
  # interface for VIDCORE_VULKAN and guards the renderer calls with
  # HAVE_VULKAN. Keep declarations only; the Vulkan implementation, assets,
  # loader and binaries remain excluded from this GLES build.
  if p not in ('LICENSE','yabause/src/vulkan/VIDVulkanCInterface.h') and (not p.startswith(('yabause/','mini18n/')) or any(x in p for x in ('/android/','/qt/','/vulkan/','/ios/','/win/','/windows/','/nanogui_resources.'))):continue
  if p in ('yabause/src/nanovg/Roboto-Bold.h','yabause/src/nanovg/Roboto-Regular.h','yabause/src/nanovg/nanovg_vulkan_osdcore.cpp'):continue
  if p!='LICENSE' and q.suffix not in text_ext and not re.match(r'^(LICENSE|COPYING|COPYRIGHT|README|AUTHORS|Makefile|CMakeLists|EULA)',n,re.I):continue
  b=z.extractfile(m).read()
  assert b'\0' not in b,p
  selected[p]=hashlib.sha256(b).hexdigest()
  f=src/p;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
if sm_selected: assert sm_order==sorted(locked), 'derived member order/set changed'
assert selected==locked,'Pirry source text lock changed'
for p in (repo/'tools/saturn-pirry/banana-port.patch',repo/'buildroot/board/duolite/rocknix-dc-saturn/pirry-lite-rgds-semantics.patch'):
 subprocess.run(['patch','-p1','--fuzz=0','--batch','--forward','-d',str(src)],input=p.read_bytes(),check=True)
theme=src/'yabause/src/retro_arena/nanogui-sdl/src/theme.cpp'
s=theme.read_text();assert s.count('#include <nanogui_resources.h>')==1
s=s.replace('#include <nanogui_resources.h>','#include <string>\n#include <stdexcept>')
start=s.index('    mFontNormal = nvgCreateFontMem(');end=s.index('    if (mFontNormal == -1',start)
# External font files preserve the actual UI, not fake/blank glyphs.
s=s[:start]+'''    // Font assets remain separate from the linked GPL program. Require
    // verified exact licensed files before runtime admission; no fallback.
    const std::string font_dir = "/usr/share/banana/pirry/fonts/";
    mFontNormal = nvgCreateFont(ctx, "sans", (font_dir + "Roboto-Regular.ttf").c_str());
    mFontBold = nvgCreateFont(ctx, "sans-bold", (font_dir + "Roboto-Bold.ttf").c_str());
    mFontIcons = nvgCreateFont(ctx, "icons", (font_dir + "entypo.ttf").c_str());
'''+s[end:]
theme.write_text(s)
osd=src/'yabause/src/nanovg/nanovg_osdcore.c';s=osd.read_text()
assert s.count('#include "Roboto-Bold.h"')==1 and s.count('#include "Roboto-Regular.h"')==1
s=s.replace('#include "Roboto-Bold.h"\n#include "Roboto-Regular.h"\n','')
a='  fontNormal = nvgCreateFontMem(vg, "sans", Roboto_Regular_ttf, Roboto_Regular_ttf_len, 0);'
b='  fontBold = nvgCreateFontMem(vg, "sans", Roboto_Bold_ttf, Roboto_Bold_ttf_len, 0);'
assert s.count(a)==1 and s.count(b)==1
s=s.replace(a,'  fontNormal = nvgFindFont(vg, "sans");\n  if (fontNormal == -1) fontNormal = nvgCreateFont(vg, "sans", "/usr/share/banana/pirry/fonts/Roboto-Regular.ttf");')
s=s.replace(b,'  fontBold = nvgFindFont(vg, "sans-bold");\n  if (fontBold == -1) fontBold = nvgCreateFont(vg, "sans-bold", "/usr/share/banana/pirry/fonts/Roboto-Bold.ttf");')
osd.write_text(s)
cm=src/'yabause/src/retro_arena/nanogui-sdl/CMakeLists.txt'
s=cm.read_text();a=s.index('# Run simple C converter to put font files into the data segment');b=s.index('# Set library type',a)
s=s[:a]+'# Banana native source: no embedded font generation; external files only.\n\n'+s[b:]
assert s.count('  nanogui_resources.cpp\n')==1;s=s.replace('  nanogui_resources.cpp\n','')
cm.write_text(s)
assert not any(f.is_file() and (f.suffix.lower() in ('.ttf','.otf','.dll','.lib','.so','.a','.png','.bin','.wav','.flac') or f.name.startswith('nanogui_resources.')) for f in src.rglob('*'))
(src/'banana-pirry-source-selection.json').write_text(json.dumps(selected,sort_keys=True,indent=2)+'\n')
print('PASS exact Pirry selected text',len(selected),'RGDS+DSP/VDP patches, external fonts only')

#!/usr/bin/env python3
"""Collect exact available source notices for the actual private native closure.

The inputs are only owner-local selected GPL source, the exact SDL2 source,
and local standard license texts. Missing independent vendor notices are
reported, not reconstructed from an unrelated release or fetched externally.
"""
import argparse,hashlib,json,pathlib
p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('sdl',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);p.add_argument('manifest',type=pathlib.Path);a=p.parse_args()
rows=[];blocks=[]
def add(name,src,part=None):
    raw=src.read_bytes();txt=raw.decode('utf-8',errors='replace') if part is None else part(raw.decode('utf-8',errors='replace'))
    blocks.append('\n===== '+name+' =====\n'+txt.rstrip()+'\n')
    rows.append({'name':name,'source_sha256':hashlib.sha256(raw).hexdigest(),'notice_sha256':hashlib.sha256(txt.encode()).hexdigest()})
d=a.source/'core/deps'
for rel in ('asio/asio/LICENSE_1_0.txt','asio/asio/COPYING','freetype/LICENSE.TXT','freetype/docs/FTL.TXT','freetype/docs/GPLv2.TXT','glm/copying.txt','libchdr/LICENSE.txt','libchdr/deps/zlib-1.3.1/LICENSE','libchdr/deps/lzma-24.05/LICENSE','libchdr/deps/zstd-1.5.6/LICENSE','libchdr/deps/zstd-1.5.6/COPYING','libjuice/LICENSE','nowide/LICENSE','picotcp/LICENSE.GPLv2','picotcp/LICENSE.GPLv3','picotcp/COPYING','tinygettext/LICENSE.md','tinygettext/external/tinycmmc/LICENSE.md','websocketpp/COPYING','xxHash/LICENSE'):
    add('core/deps/'+rel,d/rel)
for rel in ('ggpo/include/ggponet.h','json/json.hpp','libelf/src/elf.c','lzma/7zCrc.h','glad/src/gl.c'):
    add('core/deps/'+rel+' (initial notice)',d/rel,lambda s:s[:s.index('*/')+2])
add('core/deps/imgui/imgui.cpp (copyright and license reference)',d/'imgui/imgui.cpp',lambda s:'\n'.join(x for x in s.splitlines()[:40] if 'Copyright' in x or 'license' in x.lower() or 'Developed by' in x))
add('core/deps/vixl/assembler-aarch64.h (embedded notice)',next((d/'vixl').rglob('assembler-aarch64.h')),lambda s:s[:s.index('#ifndef')])
for rel in ('stb/stb_image.h','stb/stb_image_write.h'):
    add('core/deps/'+rel+' (embedded dual license)',d/rel,lambda s:s[s.rindex('ALTERNATIVE A - MIT License'):])
add('core/deps/miniupnpc/src/miniupnpc.c (embedded copyright and reference)',d/'miniupnpc/src/miniupnpc.c',lambda s:s[:s.index('#include')])
add('core/deps/miniupnpc/LICENSE (archive alias)',d/'miniupnpc/LICENSE')
add('core/deps/md5/md5.cpp (embedded upstream provenance)',d/'md5/md5.cpp',lambda s:s[:s.index('#include')])
add('core/hw/naomi/naomi_roms.cpp (GPL/LGPL metadata notice; arcade disabled)',a.source/'core/hw/naomi/naomi_roms.cpp',lambda s:s[:s.index('*/')+2])
add('SDL2 exact private source LICENSE.txt',a.sdl/'LICENSE.txt')
# Standard license texts for the explicit upstream SPDX declarations. These
# are local canonical texts, not purported missing vendor files.
for name in ('Apache-2.0','CC0-1.0'):
    add('Local standard SPDX text '+name,pathlib.Path('/usr/share/common-licenses')/name)
mit=(d/'json/json.hpp').read_text();mit=mit[mit.index('Permission is hereby'):mit.index('*/',mit.index('Permission is hereby'))].strip()
blocks.append('\n===== Standard MIT terms referenced by GGPO and Dear ImGui =====\n'+mit+'\n')
blocks.append('''
===== BSD-2-Clause terms referenced by libelf =====
Copyright (c) 1999-2004 University of New South Wales (from its actual source header).
Redistribution and use in source and binary forms, with or without modification, are permitted provided that the following conditions are met:
1. Redistributions of source code must retain the above copyright notice, this list of conditions and the following disclaimer.
2. Redistributions in binary form must reproduce the above copyright notice, this list of conditions and the following disclaimer in the documentation and/or other materials provided with the distribution.
THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

===== Corresponding source and unresolved independent notices =====
The owner's complete pinned EasyCast GPL source archive is retained locally, not redistributed here. Actual build dependency groups: asio, chdpsr, freetype, ggpo, glad, glm, imgui, json, libchdr (zlib/lzma/zstd), libelf, libjuice, lzma, md5, miniupnpc, nowide, picotcp, stb, tinygettext, vixl, websocketpp, xxHash. chdpsr/cdipsr.cpp and cdipsr.h have no standalone copyright/license header or separate license file in the provided archive. md5/md5.cpp and md5.h state upstream https://github.com/ulwanski/md5 but do not include separate license terms in the provided archive. miniupnpc's LICENSE is an alias to ../LICENSE, absent from the provided source archive; the source header's copyright/reference is retained above. These are not independent redistributability claims: retain the exact original authorized GPL aggregate and its source correspondence, private owner-local test only, no public binary distribution until independent notices are resolved. Existing system dynamic libraries and PixelifySans fonts retain their stock notices; this overlay does not copy or replace them.
''')
a.output.write_text('EasyCast native owner-local source notices\n'+''.join(blocks))
a.manifest.write_text(json.dumps({'notices':rows,'unresolved_independent':['chdpsr','md5','miniupnpc LICENSE alias'],'public_distribution':False},indent=2,sort_keys=True)+'\n')

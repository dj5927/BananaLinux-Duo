#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Owner-local source-only staging; not a legal-info receipt or full runtime.
Uses verified exact donor patch proof, with explicitly disabled unverified
country/font archive fallbacks and no copied assets or actual core binaries.
"""
import pathlib,tarfile,hashlib,shutil,json,difflib
P=pathlib.Path
archives=P('official-base-source.tar.gz')
expected='5a3d09b866f3db5ff977f45cba433994964ba39c40b3e7e1dc040b5208bad4e7'
assert hashlib.file_digest(archives.open('rb'),'sha256').hexdigest()==expected
out=P('core-compile-source');out.mkdir()
base=out/'base';base.mkdir()
vendor=set('boost cryptopp fmt oaknut dynarmic getopt inih open_source_archives faad2 soundtouch teakra zstd enet libretro-common json libressl httplib gamemode lodepng glad spirv-headers spirv-tools glslang sirit vma vulkan-headers xxHash dds-ktx nihstro microtar dllwalker cmake-modules'.split())
exts=set('.c .cc .cpp .cxx .h .hh .hpp .hxx .inl .ipp .inc .S .s .asm .cmake .in .txt .md .rst .py .sh .pl .json .xml .yml .yaml .frag .vert .geom .comp .tesc .tese .rgen .rmiss .rchit .glsl .def .rc .m4 .am .ac .mak .make .ninja .build .pc .cfg .ini .template .patch .diff .lst .csv .td .gen .symbols .map .lds .ld .exp .rules .lua .gperf .pl .md5 .sha256'.split())
allowed_generated={
 'externals/open_source_archives/include/bad_word_list.app.romfs.h':'fe040590fa035e2602c9ce25ba3cf6a208fcb72cb9d53945cbc5747610ad4e15',
 'externals/open_source_archives/include/mii.app.romfs.h':'4538bb4964ce4449732adc0bbf0faf69d7c054a0eee6d5f1dafce17bad409ad1'}
def selected(path):
 if path in allowed_generated:return True
 if 'open_source_archives/include/' in path:return False
 p=P(path); ps=p.parts;n=p.name
 if ps[0]=='externals' and len(ps)>2 and ps[1] not in vendor:return False
 if ps[0] not in {'src','externals','CMakeModules','tools','misc'} and len(ps)>1:return False
 if ps[0]=='src' and len(ps)>1 and ps[1] in {'android','citra_qt','citra','tests'}:return False
 if any(x in ps for x in ('TestData','TestVectors','testdata','test_data','samples','sample','examples','example','benchmarks','benchmark','docs','doc','assets')) and not n.lower().startswith(('license','copying','notice','copyright')):return False
 if any(x in path.lower() for x in ('keyblob','dspfirm','nintendo_bios')):return False
 return p.suffix in exts or n in {'GIT-COMMIT','GIT-TAG','CMakeLists.txt','Makefile','configure','Kconfig','AUTHORS','COPYRIGHT','COPYING','LICENSE','LICENCE','NOTICE','README','NEWS','CHANGES','ChangeLog','VERSION','.gitmodules','.gitattributes'} or n.lower().startswith(('license','licence','copying','notice','copyright'))
expected_files={}
for manifest in sorted(P(__file__).resolve().parent.glob('core-allow-*.tsv')):
 for line in manifest.read_text().splitlines():
  h,size,p=line.split('\t');assert p not in expected_files
  expected_files[p]=(h,int(size))
assert len(expected_files)==12888
kept=[];skip=[]
with tarfile.open(archives,'r:gz') as tar:
 for m in tar:
  n=m.name.removeprefix('./')
  if not n.startswith('core/') or not m.isfile():continue
  p=n[5:]
  if p not in expected_files:skip.append(p);continue
  assert selected(p),p
  b=tar.extractfile(m).read()
  try:b.decode('utf8')
  except UnicodeDecodeError:
   skip.append(p);continue
  if b'\0' in b:skip.append(p);continue
  h=hashlib.sha256(b).hexdigest()
  assert (h,len(b))==expected_files[p],p
  if p in allowed_generated:assert h==allowed_generated[p]
  a=base/p;a.parent.mkdir(parents=True,exist_ok=True);a.write_bytes(b)
  if m.mode&0o111:a.chmod(0o755)
  kept.append((p,h,len(b)))
assert {p for p,_,_ in kept}==set(expected_files)
proof=P('core-patch-proof-v4/receipt.json')
receipt=json.loads(proof.read_text());assert len(receipt['proven'])==3
# Explicitly omit two unresolved embedded fallback archives. Preserve the
# user's existing system archive lookup before this branch.
a=P('core-patch-proof-v4/opengl/src/core/file_sys/archive_ncch.cpp').read_text()
b=a
for header in ['country_list.app.romfs.h','shared_font.app.romfs.h']:
 assert b.count('#include "'+header+'"\n')==1;b=b.replace('#include "'+header+'"\n','')
start=b.index('            } else if (low == region_manifest) {')
end=b.index('            }\n        } else if (high == system_data_archive)',start)
b=b[:start]+'''            } else if (low == region_manifest || low == shared_font ||
                       low == shared_font_CHN || low == shared_font_KOR || low == shared_font_TWN) {
                // Compile-only candidate: no unverifiable embedded system data.
                // Installed owner-supplied archives are checked above.
                LOG_WARNING(Service_FS, "Owner-provided system archive not found");
'''+b[end:]
assert ('SHARED_FONT_DATA' not in b and 'COUNTRY_LIST_DATA' not in b)
assert all(k in b for k in ('GetTitleContent','MII_DATA','BAD_WORD_LIST_DATA','ResultNotFound'))
(out/'compile-only-system-archive.diff').write_text(''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='a/src/core/file_sys/archive_ncch.cpp',tofile='b/src/core/file_sys/archive_ncch.cpp')))
# Layer only the exact proven changed code, not binary or asset inputs.
for variant in ('opengl','vulkan'):
 target=out/variant;shutil.copytree(base,target)
 variant_src=P('core-patch-proof-v4')/variant
 for p in receipt['targets']:
  q=variant_src/p;t=target/p
  if q.is_file():
   t.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(q,t)
  elif t.is_file():t.unlink()
 (target/'src/core/file_sys/archive_ncch.cpp').write_text(b)
 # Core is build-only: reject any accidental production invocation of CMake
 # without explicit marker. This does not authorize runtime install.
 cmake=target/'CMakeLists.txt'
 text=cmake.read_text()
 import re
 marker=re.search(r'^cmake_minimum_required\(.*?\)\s*$',text,re.M)
 assert marker
 text=text[:marker.end()]+'\n\nif(NOT BANANA_PEEL_COMPILE_ONLY)\n    message(FATAL_ERROR "This reviewed source stage is compile-only")\nendif()\n'+text[marker.end():]
 cmake.write_text(text)
 # The lock records actual source content, not claims from original archive.
 (target/'BANANA-SOURCE-BOUNDARY.txt').write_text('compile-only: country/shared font fallback withheld; no runtime admission\n')
meta={'source_sha256':expected,'donor_tree_proofs':receipt['proven'],'selected_files':kept,
      'withheld_paths':skip,'missing_features':['embedded country list fallback','embedded shared-font fallback'],
      'purpose':'compile-only source stage; no actual compile, no corresponding-source closure'}
(out/'inventory.json').write_text(json.dumps(meta,indent=2)+'\n')
print('selected',len(kept),'withheld',len(skip),'source bytes',sum(x[2] for x in kept))
print('archive patch',hashlib.sha256((out/'compile-only-system-archive.diff').read_bytes()).hexdigest())

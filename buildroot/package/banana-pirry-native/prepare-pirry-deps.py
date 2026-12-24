#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Exact dependency extraction and external-project cross/native compiler separation."""
import hashlib,json,re,subprocess,sys,tarfile
from pathlib import Path,PurePosixPath
src=Path(sys.argv[1]).resolve();dl=Path(sys.argv[2]).resolve();repo=Path(sys.argv[3]).resolve()
pkg=Path(__file__).resolve().parent
deps=src/'banana-deps';deps.mkdir()
lock=json.loads((pkg/'dependency-sources.json').read_text())
for name,row in lock.items():
 archive=dl/row['filename']
 assert hashlib.file_digest(archive.open('rb'),'sha256').hexdigest()==row['sha256'],name
 root=src/'yabause/src/retro_arena/nanogui-sdl/ext/eigen' if name=='eigen' else deps/name
 root.mkdir(parents=True,exist_ok=True)
 selected={}
 with tarfile.open(archive) as t:
  for m in t:
   p=PurePosixPath(m.name);assert not p.is_absolute() and '..' not in p.parts and p.parts[0]==row['prefix'],p
   if len(p.parts)==1 or not m.isfile():continue
   rel='/'.join(p.parts[1:])
   if name=='eigen':
    keep=rel.startswith(('Eigen/','unsupported/Eigen/')) or ('/' not in rel and p.name.upper().startswith(('COPYING','LICENSE','README','NOTICE')))
   elif name=='json':keep=rel.startswith('single_include/') or ('/' not in rel and p.name.upper().startswith(('COPYING','LICENSE','README','NOTICE')))
   elif name=='zlib':
    # The pinned upstream CMake unconditionally enumerates the Windows
    # version-resource script on non-MinGW (even for Linux generation).
    # Its UNIX shared-library link also needs the upstream version script.
    # Select only these two exact source text paths, not a broad platform tree.
    keep=rel in ('win32/zlib1.rc','zlib.map') or ('/' not in rel and (p.suffix.lower() in ('.c','.h','.cmakein','.in','.txt','.3','.md') or p.name in ('CMakeLists.txt','ChangeLog','FAQ','README','LICENSE'))) or (rel.startswith('test/') and p.suffix.lower()=='.c')
   else:keep=True # libchdr already exact selected text, never fetch media.
   if not keep:continue
   b=t.extractfile(m).read();assert b'\0' not in b,rel
   selected[rel]=hashlib.sha256(b).hexdigest()
   dest=root/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
 if name in ('zlib','libchdr'):
  prefix='' if name=='zlib' else 'deps/zlib-1.2.11/'
  assert all(prefix+p in selected for p in ('win32/zlib1.rc','zlib.map')), 'missing pinned zlib CMake/link source text'
 if name=='libchdr':
  manifest=json.loads((pkg/'libchdr-selected-source-manifest.json').read_text())
  assert selected=={x['path']:x['sha256'] for x in manifest['files']}
 print('PASS selected dependency',name,len(selected))
# Existing verified network-disabled source transformations.
subprocess.run([sys.executable,'-B',str(repo/'tools/duolite/prepare-pirry-ci.py'),str(src),str(deps)],check=True)
for name in ('external_libchdr.cmake','external_zlib.cmake'):
 p=src/'yabause/CMake/Packages'/name;s=p.read_text()
 # Native source release configured only Android/iOS nested cross toolchains.
 # For the Linux cross target, pass the exact parent sysroot file to target
 # dependencies, not the host Musashi generator.
 old='else()\n  set(ADDITIONAL_CMAKE_ARGS\n    -DCMAKE_C_COMPILER=${CMAKE_C_COMPILER}\n    -DCMAKE_CXX_COMPILER=${CMAKE_CXX_COMPILER}\n    -DCMAKE_SYSTEM_NAME=${CMAKE_SYSTEM_NAME}\n    -DCMAKE_SYSTEM_PROCESSOR=${CMAKE_SYSTEM_PROCESSOR})\nendif()'
 assert s.count(old)==1,name
 new="""elseif(CMAKE_CROSSCOMPILING)
  if(NOT CMAKE_TOOLCHAIN_FILE)
    message(FATAL_ERROR "Pirry native dependency requires target toolchain")
  endif()
  set(ADDITIONAL_CMAKE_ARGS
    -DCMAKE_TOOLCHAIN_FILE:FILEPATH=${CMAKE_TOOLCHAIN_FILE}
    -DCMAKE_SKIP_RPATH:BOOL=ON
    -DCMAKE_POLICY_VERSION_MINIMUM=3.10)
"""+old
 s=s.replace(old,new);p.write_text(s)
p=src/'yabause/src/CMakeLists.txt';s=p.read_text()
old='''        SOURCE_DIR ${CMAKE_CURRENT_SOURCE_DIR}/musashi
        CMAKE_GENERATOR "${CMAKE_GENERATOR}"
        INSTALL_COMMAND ""'''
new='''        SOURCE_DIR ${CMAKE_CURRENT_SOURCE_DIR}/musashi
        CMAKE_GENERATOR "${CMAKE_GENERATOR}"
        CMAKE_ARGS -DCMAKE_C_COMPILER=/usr/bin/cc -DCMAKE_CXX_COMPILER=/usr/bin/c++ -DCMAKE_POLICY_VERSION_MINIMUM=3.10
        INSTALL_COMMAND ""'''
assert s.count(old)==1;s=s.replace(old,new);p.write_text(s)
p=src/'yabause/src/retro_arena/main.cpp';s=p.read_text()
needle='  /* This build is a Lite-only Adreno candidate, no Mali loader or master fallback. */'
assert s.count(needle)==1;s=s.replace(needle,'  volatile bool banana_compile_only = true;\n  if (banana_compile_only) return 78;\n'+needle);p.write_text(s)
print('PASS offline CMake target sysroot, host generator, no runtime, external fonts')

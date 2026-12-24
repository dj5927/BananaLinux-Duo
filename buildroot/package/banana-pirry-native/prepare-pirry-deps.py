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
assert s.count(old)==1;s=s.replace(old,new)
# The pinned core's OpenGL block also owns the GLES renderer and parent-scope
# definitions/includes. Linux retro_arena USE_EGL must not be gated by
# FindOpenGL, which needs desktop GL/GLX absent from a GLES-only target.
old='\tinclude(FindOpenGL)\n\tif (OPENGL_FOUND )'
new='''	set(BANANA_PIRRY_EGL_BACKEND OFF)
	if(CMAKE_SYSTEM_NAME STREQUAL "Linux" AND YAB_PORTS STREQUAL "retro_arena" AND USE_EGL)
		find_path(BANANA_PIRRY_EGL_INCLUDE_DIR EGL/egl.h ONLY_CMAKE_FIND_ROOT_PATH)
		find_path(BANANA_PIRRY_GLES_INCLUDE_DIR GLES3/gl3.h ONLY_CMAKE_FIND_ROOT_PATH)
		find_library(BANANA_PIRRY_EGL_LIBRARY NAMES EGL ONLY_CMAKE_FIND_ROOT_PATH)
		find_library(BANANA_PIRRY_GLES_LIBRARY NAMES GLESv2 ONLY_CMAKE_FIND_ROOT_PATH)
		if(NOT EXISTS "${BANANA_PIRRY_EGL_INCLUDE_DIR}/EGL/egl.h" OR
		   NOT EXISTS "${BANANA_PIRRY_GLES_INCLUDE_DIR}/GLES3/gl3.h" OR
		   NOT EXISTS "${BANANA_PIRRY_EGL_LIBRARY}" OR
		   NOT EXISTS "${BANANA_PIRRY_GLES_LIBRARY}")
			message(FATAL_ERROR "Pirry native requires target EGL and GLES3 headers/libraries")
		endif()
		include_directories("${BANANA_PIRRY_EGL_INCLUDE_DIR}" "${BANANA_PIRRY_GLES_INCLUDE_DIR}")
		set(BANANA_PIRRY_EGL_BACKEND ON)
		set(BANANA_GL_BACKEND_FOUND ON)
		message(STATUS "Pirry native target EGL/GLES renderer: ${BANANA_PIRRY_EGL_LIBRARY};${BANANA_PIRRY_GLES_LIBRARY}")
	else()
		include(FindOpenGL)
		set(BANANA_GL_BACKEND_FOUND ${OPENGL_FOUND})
	endif()
	if (BANANA_GL_BACKEND_FOUND)'''
assert s.count(old)==1;s=s.replace(old,new)
old='\t\t\tset(YABAUSE_LIBRARIES ${YABAUSE_LIBRARIES} EGL GLESv2)'
new='''			if(BANANA_PIRRY_EGL_BACKEND)
				set(YABAUSE_LIBRARIES ${YABAUSE_LIBRARIES} "${BANANA_PIRRY_EGL_LIBRARY}" "${BANANA_PIRRY_GLES_LIBRARY}")
			else()
				set(YABAUSE_LIBRARIES ${YABAUSE_LIBRARIES} EGL GLESv2)
			endif()'''
assert s.count(old)==1;s=s.replace(old,new)
old='\t\tinclude(FindGLUT)\n\t\tif (GLUT_FOUND)'
new='\t\tif(NOT BANANA_PIRRY_EGL_BACKEND)\n\t\t\tinclude(FindGLUT)\n\t\tendif()\n\t\tif (NOT BANANA_PIRRY_EGL_BACKEND AND GLUT_FOUND)'
assert s.count(old)==1;s=s.replace(old,new)
old='\tendif(OPENGL_FOUND)'
assert s.count(old)==1;s=s.replace(old,'\tendif(BANANA_GL_BACKEND_FOUND)');p.write_text(s)
p=src/'yabause/src/retro_arena/main.cpp';s=p.read_text()
needle='  /* This build is a Lite-only Adreno candidate, no Mali loader or master fallback. */'
assert s.count(needle)==1;s=s.replace(needle,'  volatile bool banana_compile_only = true;\n  if (banana_compile_only) return 78;\n'+needle);p.write_text(s)
print('PASS offline CMake target sysroot, host generator, no runtime, external fonts')

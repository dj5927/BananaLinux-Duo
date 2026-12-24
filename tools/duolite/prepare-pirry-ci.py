#!/usr/bin/env python3
"""Exact pinned-source transformations; no network or device access."""
import argparse
from pathlib import Path
import re

def replace(path, old, new):
    data = path.read_text()
    if data.count(old) != 1:
        raise ValueError(f"unexpected source context at {path}: {old!r}")
    path.write_text(data.replace(old, new, 1))

def prepare(src, deps):
    base = src / 'yabause'
    pkg = base / 'CMake/Packages'
    retro = base / 'src/retro_arena'
    replace(pkg / 'external_libchdr.cmake',
        '  GIT_REPOSITORY "https://github.com/devmiyax/libchdr.git"\n  GIT_TAG "074ff1614f2a685f2b5a95b0e788bff6297d5680"',
        f'  SOURCE_DIR "{deps / "libchdr"}"\n  DOWNLOAD_COMMAND ""\n  UPDATE_COMMAND ""')
    replace(pkg / 'external_zlib.cmake',
        '    GIT_REPOSITORY ${ZLIB_URL}\n    GIT_TAG ${ZLIB_TAG}',
        f'    SOURCE_DIR "{deps / "zlib"}"\n    DOWNLOAD_COMMAND ""\n    UPDATE_COMMAND ""')
    replace(retro / 'CMakeLists.txt',
        '     GIT_REPOSITORY https://github.com/nlohmann/json.git\n     # For shallow git clone (without downloading whole history)\n     #GIT_SHALLOW 1\n     # For point at certain tag\n     GIT_TAG v3.2.0',
        f'     SOURCE_DIR "{deps / "json"}"\n     DOWNLOAD_COMMAND ""\n     UPDATE_COMMAND ""')
    replace(retro / 'CMakeLists.txt',
        'set(EXTERNAL_JSON_INCLUDE_DIR "${CMAKE_CURRENT_BINARY_DIR}/Json/src/Json/single_include")',
        f'set(EXTERNAL_JSON_INCLUDE_DIR "{deps / "json" / "single_include"}")')
    # Remove upstream manual git pull target, which is not part of a build.
    replace(retro / 'CMakeLists.txt',
        ' add_custom_target(external-Json-update\n     COMMENT "Updated Nlohmann/Json"\n     WORKING_DIRECTORY ${CMAKE_CURRENT_BINARY_DIR}/Json/src/Json\n     COMMAND ${GIT_EXECUTABLE} pull\n     DEPENDS Json)\n',
        '')
    # Existing executable initializes HOME/input before help. Read-only CLI
    # must be independent of the immutable runtime lease, not bypass it.
    replace(retro / 'main.cpp', '  /* This build is a Lite-only Adreno candidate, no Mali loader or master fallback. */',
        '''  if (argc == 2 && (!strcmp(argv[1], "--help") || !strcmp(argv[1], "-h") || !strcmp(argv[1], "--h"))) {
    printf("Yaba Sanshiro Pirry %s: -b BIOS -i ISO -r resolution -nf --version\\n", YAB_VERSION);
    return 0;
  }
  if (argc == 2 && (!strcmp(argv[1], "--version") || !strcmp(argv[1], "-v"))) {
    printf("YabaSanshiro version %s(%s)\\n", YAB_VERSION, GIT_SHA1);
    return 0;
  }
  /* This build is a Lite-only Adreno candidate, no Mali loader or master fallback. */''')
    # Same compatibility floor as the pinned ROCKNIX cross recipe.
    for path in list(base.rglob('CMakeLists.txt')) + list(deps.rglob('CMakeLists.txt')):
        text = path.read_text()
        updated = re.sub(r'(?im)^\s*cmake_minimum_required\s*\(\s*VERSION\s+2\.[0-9.]+\s*\)', 'cmake_minimum_required(VERSION 3.5)', text)
        if updated != text:
            path.write_text(updated)

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('source', type=Path)
    p.add_argument('deps', type=Path)
    args = p.parse_args()
    prepare(args.source.resolve(), args.deps.resolve())

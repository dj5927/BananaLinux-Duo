#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Configure/build exact-derived core variant via the real Buildroot toolchain.
This command is not a runtime or redistribution qualification.
"""
import argparse, hashlib, json, os, subprocess
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--source',type=Path,required=True)
p.add_argument('--build',type=Path,required=True)
p.add_argument('--cache-lock',type=Path,required=True)
p.add_argument('--toolchain',type=Path,required=True)
p.add_argument('--cmake',type=Path,required=True)
p.add_argument('--variant',choices=['opengl','vulkan'],required=True)
p.add_argument('--jobs',type=int,default=2)
p.add_argument('--configure-only',action='store_true')
a=p.parse_args()
s=a.source.resolve(strict=True);b=a.build.absolute()
assert (s/'BANANA-SOURCE-BOUNDARY.txt').read_text()=='compile-only: country/shared font fallback withheld; no runtime admission\n'
assert not b.exists()
assert a.toolchain.is_absolute() and a.toolchain.is_file() and a.cmake.is_absolute() and os.access(a.cmake,os.X_OK)
assert 1<=a.jobs<=32
raw=a.cache_lock.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='074e6000fa8779205a015add5d8ecbd030a7a9bda40bbd1f7fb16beed89e27d6'
cfg=json.loads(raw)
opts=cfg['cache'].copy();assert opts['ENABLE_BUILTIN_KEYBLOB']=='OFF' and opts['ENABLE_LIBRETRO']=='ON'
# Exact donor ARMv8-A flags, Buildroot supplies the target compiler/sysroot.
flags='-march=armv8-a -mtune=cortex-a73 -mno-outline-atomics'
opts.update(CMAKE_TOOLCHAIN_FILE=str(a.toolchain),CMAKE_C_FLAGS=flags,CMAKE_CXX_FLAGS=flags,
            CMAKE_SKIP_RPATH='ON',CMAKE_BUILD_WITH_INSTALL_RPATH='OFF',
            CMAKE_POLICY_VERSION_MINIMUM='3.10',BUILD_TESTING='OFF',
            FETCHCONTENT_FULLY_DISCONNECTED='ON',BANANA_PEEL_COMPILE_ONLY='ON',
            ENABLE_VULKAN='ON' if a.variant=='vulkan' else 'OFF')
assert cfg['generator']=='Ninja' and cfg['target']=='azahar_libretro'
cmd=[str(a.cmake),'-S',str(s),'-B',str(b),'-G','Ninja',*[f'-D{k}={v}' for k,v in sorted(opts.items())]]
subprocess.run(cmd,check=True)
if not a.configure_only:
    subprocess.run([str(a.cmake),'--build',str(b),'--target','azahar_libretro','--parallel',str(a.jobs)],check=True)
    elf=b/'bin/Release/azahar_libretro.so'
    with elf.open('rb') as f: ident=f.read(20)
    if len(ident)!=20 or ident[:6]!=b'\x7fELF\x02\x01' or ident[18:20]!=b'\xb7\x00':
        raise ValueError("Expected target AArch64 ELF")
    print(elf,hashlib.file_digest(elf.open('rb'),'sha256').hexdigest())
    # Actual readelf NEEDED/RPATH/symbol evidence and source/legal inventory
    # are mandatory at the independent package-only gate; no install here.

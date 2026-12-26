"""Cross-compile the filter against the original PCSX2 key types and replay under QEMU."""
from pathlib import Path
import shlex
import subprocess as sp
import sys

out = Path(sys.argv[1]).resolve()
src = out/'build/banana-armsx2-28dba6071d25398032d830eda9ce3f675ac0e645'
cwd = src/'buildroot-build/pcsx2-sdl'
cm = cwd/'CMakeFiles/pcsx2-sdl.dir'
link = shlex.split((cm/'link.txt').read_text())
flags = [arg for line in (cm/'flags.make').read_text().splitlines()
         if line.startswith('CXX_') for arg in shlex.split(line.split(' = ',1)[1])]
exe = Path.cwd()/'test-pad98'
sp.run([*link[:2],*flags,'-ffunction-sections','-c',
        '-I'+str(src/'pcsx2-sdl'),'-include',cm/'cmake_pch.hxx',
        Path(__file__).resolve().with_name('test-pad.cpp'),'-o',exe.with_suffix('.o')],cwd=cwd,check=True)
sp.run([out/'host/bin/aarch64-linux-g++', '-Wl,--gc-sections',exe.with_suffix('.o'),'-o',exe],check=True)
sp.run(['qemu-aarch64','-cpu','cortex-a53','-L',out/'host/aarch64-buildroot-linux-gnu/sysroot',exe],check=True)

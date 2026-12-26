from pathlib import Path
import sys,subprocess as sp,shlex
here=Path(__file__).resolve().parent
src=Path(sys.argv[1]).resolve()
cwd=src/'buildroot-build/pcsx2-sdl'
cm=cwd/'CMakeFiles/pcsx2-sdl.dir'
args=shlex.split((cm/'link.txt').read_text())
flags=[v for line in (cm/'flags.make').read_text().splitlines() if line.startswith('CXX_') for v in shlex.split(line.split(' = ',1)[1])]
out=Path(sys.argv[2]).resolve()
from integrate import integrate
integrate(src,cwd,cm,args,flags,out)
obj=out/'native.o'
sp.run([*args[:2],*flags,'-I'+str(src/'pcsx2-sdl'),'-include',cm/'cmake_pch.hxx','-c',here/'native.cpp','-o',obj],cwd=cwd,check=True)
args[args.index('-o')+1]=out/'test'
args.insert(args.index('-o'),str(obj))
args.append('-Wl,--wrap=main')
sp.run(args,cwd=cwd,check=True)

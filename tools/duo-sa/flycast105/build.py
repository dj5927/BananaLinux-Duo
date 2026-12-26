"""Recompile the private Lite entry point and relink into a fresh directory."""
from pathlib import Path
import hashlib
import shlex
import subprocess as sp
import sys

base=Path(sys.argv[1]).resolve(strict=True)
build=base/'build'
source=base/'source/core/linux-dist/main.cpp'
here=Path(__file__).resolve().parent
out=Path.cwd()
if any((out/p).exists() for p in ('main.cpp','main.o','flycast')):
    raise ValueError('use a fresh build directory')
def verify(path,pin):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=pin:
        raise ValueError(path)
verify(source,'ba1cf4f771afbf9290092e373b038b2703d86a9cbfbd717b08ba9fdc2d01c0bd')
verify(build/'flycast','2f72bb0e81508c752438d8bfb7cd9c728d06fc9366c3bd81e1b444ed9e73b3ca')
s=source.read_text()
a=s.index('static bool banana_private_top(')
b=s.index('int main(',a)
guard=s[a:b]
if guard.count('argc!=2')!=1 or guard.count('argv[1]')!=2:
    raise ValueError('unknown entry point')
guard=guard.replace('if (argc!=2 ||','const char *rom=banana_dc::game(argc,argv);\n\tif (!rom ||').replace('argv[1]','rom')
(out/'main.cpp').write_text(s[:a]+'#include "profile.h"\n'+guard+s[b:])
commands=sp.check_output(['ninja','-t','commands','flycast'],cwd=build,text=True).splitlines()
unit,=[shlex.split(line) for line in commands if line.endswith(' -c '+str(source))]
obj=unit[unit.index('-o')+1]
unit=unit[:unit.index('-MD')]+['-I'+str(here),'-I'+str(source.parent),'-c',str(out/'main.cpp'),'-o',str(out/'main.o')]
link=shlex.split(commands[-1])
if link[:2]!=[':', '&&'] or link[-2:]!=['&&',':'] or link.count(obj)!=1:
    raise ValueError('unexpected Ninja link rule')
link=link[2:-2]
link[link.index(obj)]=str(out/'main.o')
link[link.index('-o')+1]=str(out/'flycast')
link[link.index('-flto=auto')]='-flto=2'
for cmd in (unit,link):
    sp.run(cmd,cwd=build,check=True)
print('PASS',hashlib.sha256((out/'flycast').read_bytes()).hexdigest())

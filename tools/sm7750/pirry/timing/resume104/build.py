from pathlib import Path
import shlex
import subprocess as sp
import sys
import resume

trace = sys.argv[1:2] == ['--pause-markers']
source, fps, audio, threads, strip = [Path(p).resolve(strict=True) for p in sys.argv[2 if trace else 1:]]
here = Path.cwd()
src = source/'yabause/src'
build = source/'banana-build/src'
arena = build/'retro_arena'
main = arena/'CMakeFiles/yabause-retro-arena.dir'
shared = (fps/'sm7750-owner-test.h').is_file()
link = shlex.split((main/'link.txt').read_text())
if (here/'engine').exists():
    raise ValueError('use a fresh candidate directory')


def compile_unit(name, text, config, extra):
    unit = here/(name+'.cpp')
    obj = here/(name+'.o')
    unit.write_text(text)
    flags = [arg for line in (config/'flags.make').read_text().splitlines()
             if line.startswith('CXX_') for arg in shlex.split(line.split(' = ',1)[1])]
    sp.run(link[:2]+flags+extra+['-c',unit,'-o',obj],cwd=arena,check=True)
    return str(obj)


options = ['-I'+str(fps),'-I'+str(src/'retro_arena')]
if shared:
    options += ['-I'+str(arena),'-std=c++17','-DBANANA_SM7750_OWNER_TEST']
text = resume.main(fps/'main.cpp',shared)
if trace:
    text = resume.markers(text)
entry = compile_unit('main',text,main,options)
vdp = compile_unit('vdp2',resume.limiter(src/'vdp2.cpp'),build/'CMakeFiles/yabause.dir',
                   ['-I'+str(src),'-I'+str(build)])
link[link.index('CMakeFiles/yabause-retro-arena.dir/main.cpp.o')] = entry
i = link.index('../libyabause.a')
link[i:i] = [vdp,str(audio),str(threads)]
link[link.index('-o')+1] = str(here/'pirry')
sp.run(link,cwd=arena,check=True)
sp.run([strip,'-o','engine','pirry'],check=True)

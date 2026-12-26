"""Build the two private Lite executables in a new, disposable directory."""
import hashlib
from pathlib import Path
import shlex
import shutil
import subprocess as sp
import sys

tools = Path(__file__).resolve().parent
sys.path.insert(0, str(tools.parent/'publisher'))
from linkfix import bind_publisher, check_engine, check_map

args = sys.argv[1:]
input98 = args[:1] == ['--input98']
tree, out, original, dest = (Path(p).resolve() for p in args[int(input98):])
sp.run(['sha256sum', '-c', tools/'result.sha256'], cwd=tree, check=True)
dest.mkdir(mode=0o700)
src = out/'build/banana-armsx2-28dba6071d25398032d830eda9ce3f675ac0e645'
build = src/'buildroot-build'
frontend = build/'pcsx2-sdl'
link = shlex.split((frontend/'CMakeFiles/pcsx2-sdl.dir/link.txt').read_text())
mapfile = dest/'engine.map'
bind_publisher(link, original, mapfile)
archive = dest/'libpcsx2.a'
shutil.copyfile(original, archive)
if link.count(str(original)) != 1:
    raise ValueError('expected exactly one private archive')
link[link.index(str(original))] = str(archive)
for unit in ('GSHeadlessPresent.cpp', 'Main.cpp', 'armsx2-presenter.c'):
    shutil.copyfile(tree/'ps2'/unit, dest/unit)
for header in ('banana_owner_controls.h', 'banana_owner_profile.h'):
    shutil.copyfile(tree/'ps2'/header, dest/header)
shutil.copyfile(tools/'owner-output.h', dest/'owner-output.h')
if input98:
    script = tools.parents[2]/'sm7750/ps2/input98/apply98.py'
    sp.run([sys.executable, '-B', script, dest/'Main.cpp'], check=True)
for name, unit in [('PCSX2', 'GSHeadlessPresent.cpp'), ('pcsx2-sdl', 'Main.cpp')]:
    folder = build/name.lower()
    d = folder/'CMakeFiles'/(name+'.dir')
    flags = [line.split(' = ', 1)[1] for line in (d/'flags.make').read_text().splitlines()
             if line.startswith('CXX_')]
    args = link[:2] + shlex.split(' '.join(flags)) + [
        '-DBANANA_OWNER_ARMSX2_PRIVATE_TEST=1', '-I'+str(src/name.lower()),
        '-include', d/'cmake_pch.hxx', '-o', dest/(unit+'.o'), '-c', dest/unit]
    sp.run(args, cwd=folder, check=True)
obj = dest/'GSHeadlessPresent.cpp.o'
sp.run(['ar', 'rs', archive, obj], check=True)
if sp.check_output(['ar', 'p', archive, obj.name]) != obj.read_bytes():
    raise ValueError('archive did not retain the rebuilt publisher')
engine = dest/'armsx2-sdl'
link[link.index('-o')+1] = str(engine)
link[link.index('CMakeFiles/pcsx2-sdl.dir/Main.cpp.o')] = str(dest/'Main.cpp.o')
sp.run(link, cwd=frontend, check=True)
sp.run([out/'host/bin/aarch64-linux-strip', '--strip-unneeded', engine], check=True)
sp.run([out/'host/bin/aarch64-linux-gcc', '-std=c11', '-Os', '-Wall', '-Wextra',
        '-Werror', 'armsx2-presenter.c', '-o', 'armsx2-presenter', '-lSDL3', '-ldl', '-s'],
       cwd=dest, check=True)
check_engine(engine)
check_map(mapfile, archive)
sp.run([sys.executable, '-B', tools.parent/'publisher/check-link.py', engine,
        archive, mapfile, out/'host/bin/aarch64-linux-objdump'], check=True)
for f in (engine, dest/'armsx2-presenter'):
    print(hashlib.sha256(f.read_bytes()).hexdigest(), f.name)

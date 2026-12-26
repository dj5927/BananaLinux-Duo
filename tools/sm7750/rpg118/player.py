"""Recompile only the EasyRPG SDL adapter in a private scratch directory."""
from pathlib import Path
import hashlib, shlex, sys, subprocess
src=Path(sys.argv[1]).resolve(strict=True)
build=src/'buildroot-build'
sdl=src/'src/platform/sdl'
out=Path.cwd()
header=sdl/'banana_duolite_parent.h'
unit=sdl/'sdl2_ui.cpp'
assert hashlib.sha256(header.read_bytes()).hexdigest()=='9f303cd0c172ea0589c98f4c21be0a70154ee221f619b852426a378ea58f4824'
assert hashlib.sha256(unit.read_bytes()).hexdigest()=='ac344977fe71d5b1c6952b4dac67eb49bb93ecdc79c93241bca036514de09e66'
assert not any((out/f).exists() for f in (unit.name,header.name,'ui.o','easyrpg-player'))
s=header.read_text().replace('duolite-easyrpg-owner-v1','sm7750-easyrpg-owner-v1')
s=s.replace('uid_t owner=0','uid_t owner=1000').replace('s.st_uid==0','s.st_uid==1000')
s=s.replace('O_CREAT|O_TRUNC','O_CREAT|O_EXCL')
(out/header.name).write_text(s)
(out/unit.name).write_bytes(unit.read_bytes())
obj='CMakeFiles/EasyRPG_Player.dir/src/platform/sdl/sdl2_ui.cpp.o'
cmake=build/'CMakeFiles/EasyRPG_Player.dir'
flags=[v.split(' = ',1)[1] for v in (cmake/'flags.make').read_text().splitlines() if v.startswith('CXX_')]
link=shlex.split((build/'CMakeFiles/EasyRPG_Player_exe.dir/link.txt').read_text())
assert link.count(obj)==1 and link[0].endswith('aarch64-linux-g++')
cmd=link[:2]+shlex.split(' '.join(flags))+['-I'+str(sdl),'-c',str(out/unit.name),'-o',str(out/'ui.o')]
link[link.index(obj)]=str(out/'ui.o')
link[link.index('-o')+1]=str(out/'easyrpg-player')
for args in (cmd,link,[link[0].replace('linux-g++','linux-strip'),str(out/'easyrpg-player')]):
    subprocess.run(args,cwd=build,check=True)
print('PLAYER-PASS',hashlib.sha256((out/'easyrpg-player').read_bytes()).hexdigest())

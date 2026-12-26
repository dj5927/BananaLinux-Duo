"""Build an isolated SM7750 headless PS2 engine. No marker or launcher."""
import hashlib
from pathlib import Path
import shlex
import shutil
import subprocess as sp
import sys

tree,out,dest,tools=map(lambda arg:Path(arg).resolve(),sys.argv[1:])
def pin(path,digest):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError(f'unexpected source: {path}')
pin(tree/'Main.cpp','e89a580c1cb830b128b3a33d7ae09b4dd6f65c2b3191c3a613bcdb64ae974ebd')
pin(tree/'GSHeadlessPresent.cpp','9d2d98c60fa3f701f69d2d4d60670126e1b013d699271039e1ff995f0c51265c')
pin(tree/'banana_owner_controls.h','43da36f24ce9dd701e7ae52e0441432f1b067da4947a0ea869493ca5b4591639')
pin(tree/'banana_owner_profile.h','358f925a148ee3c88a947d16493446328e6eeae91b741cccbac57b627202799b')
dest.mkdir(mode=0o700)
src = out/'build/banana-armsx2-28dba6071d25398032d830eda9ce3f675ac0e645'
build = src/'buildroot-build'
frontend = build/'pcsx2-sdl'
link = shlex.split((frontend/'CMakeFiles/pcsx2-sdl.dir/link.txt').read_text())
mapfile = dest/'engine.map'
original=build/'pcsx2/libpcsx2.a'
pin(original,'07df2e9d5e7abfad319feb5740090a35e03f100254a28dd62a1551a10779f9f2')
archive=dest/'libpcsx2.a'
shutil.copyfile(original,archive)
targets=[i for i,a in enumerate(link) if Path(a).name=='libpcsx2.a']
if not targets or any(link[i]!='../pcsx2/libpcsx2.a' for i in targets):
    raise ValueError('unrecognized link')
for i in targets:
    link[i]=str(archive)
link.append('-Wl,-Map='+str(mapfile))
for unit in ('GSHeadlessPresent.cpp','banana_owner_controls.h','banana_owner_profile.h'):
    shutil.copyfile(tree/unit,dest/unit)
shutil.copyfile(tools/'output/owner-output.h',dest/'owner-output.h')
s=(tree/'Main.cpp').read_text()
for old,new in [
    ('/usr/lib/banana/owner-gpu-test/ppsspp/assets/', '/usr/lib/banana/sm7750-ps2-test/fonts/'),
    ('/data/banana/owner-gpu-test/ps2/', '/data/banana/sm7750-sa-test/ps2/'),
    ('/etc/banana/owner-gpu-test','/etc/banana/sm7750-ps2-owner-test'),
    ('duolite-headless-v1','sm7750-headless-v1'),
    ('duolite-owner-gpu-test-v1','sm7750-ps2-owner-test-v1'),
    ('owner_mode && !std::strcmp(owner_mode,','geteuid()==1000 && getegid()==1000 && owner_mode && !std::strcmp(owner_mode,')]:
    if s.count(old)!=1:
        raise ValueError(old)
    s=s.replace(old,new)
from input98.apply98 import apply
s = apply(s,dest)
(dest/'Main.cpp').write_text(s)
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
sp.run([sys.executable,'-B',tools/'publisher/check-link.py',engine,
        archive,mapfile,out/'host/bin/aarch64-linux-objdump'],check=True)
print(hashlib.sha256(engine.read_bytes()).hexdigest())

"""Recompile the shared private entry point and relink into a fresh directory."""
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
ui=Path(sys.argv[2]).resolve()
verify(ui/'sm7750-owner-test.h','8369bda53c6be27526acb5e4fd5ccf7287248b9dacd885ae1bb79cdc3cb5f01d')
guard=guard[:guard.index('!banana_marker(')]+guard[guard.index('lstat("/etc/banana/update-enabled"'):]
guard=guard.replace('duolite-easycast-sa-top-owner-test-v1','sm7750-flycast-owner-test-v1')
guard=guard.replace('lstat("/etc/banana/update-enabled",&marker)==0 ||','lstat("/etc/banana/update-enabled",&marker)==0 || errno!=ENOENT ||')
guard=guard[:guard.index('// Strict private SDL2')]+ 'return shared_display(getenv("BANANA_BOARD"),(int)n);\n}\n'
guard=guard[:guard.index('stat("/proc/1/ns/net"')]+ '!shared_net(active_net) || '+guard[guard.index('!banana_env("SDL_VIDEODRIVER"'):]
guard=guard.replace('active_net{}, init_net{}','active_net{}')
assert 'stat("/proc/self/ns/net"' in guard and 'banana_dc::game' in guard and 'duolite' not in guard
entry=s[b:]
assert entry.count('mainui_loop();')==1
entry=entry.replace('mainui_loop();','if (!dc_menu::start()) { flycast_term(); return 69; }\n\t\tmainui_loop();')
(out/'main.cpp').write_text(s[:a]+'#include "profile.h"\n#include "session.h"\n#include "control.h"\n'+guard+entry)
commands=sp.check_output(['ninja','-t','commands','flycast'],cwd=build,text=True).splitlines()
unit,=[shlex.split(line) for line in commands if line.endswith(' -c '+str(source))]
obj=unit[unit.index('-o')+1]
unit=unit[:unit.index('-MD')]+['-I'+str(here),'-I'+str(here.parent/'pirry'),'-I'+str(here.parents[1]/'duo-sa/flycast105'),'-I'+str(ui),'-I'+str(source.parent),'-c',str(out/'main.cpp'),'-o',str(out/'main.o')]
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

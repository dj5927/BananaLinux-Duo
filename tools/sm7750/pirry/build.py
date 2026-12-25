from pathlib import Path as P
import shlex, subprocess as sp, sys, shutil
src, panel, guard, ui = (P(arg).resolve() for arg in sys.argv[1:])
w=P.cwd()
import hashlib
for path, expected in [
    (panel/'main.cpp', 'ab591068f526de0e0932447c32e44641062c8adb5ff8ad43c21c09ddef9b26d3'),
    (panel/'lite-surface.h', 'b076840f1ea078e7aed62d1b363aa9d6ed82dde2c07be9678668bdd9c8452871'),
    (guard, 'e91aa4f942f641afe316602a44a2b3859b1f23b15412f9bfc7ed75be8616e1e6'),
    (ui/'sm7750-owner-test.h', '8369bda53c6be27526acb5e4fd5ccf7287248b9dacd885ae1bb79cdc3cb5f01d')]:
    if hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
        raise SystemExit(f"unexpected source {path}")
build=src/'banana-build/src/retro_arena'
d=build/'CMakeFiles/yabause-retro-arena.dir'
main=w/'main.cpp'
s=(panel/'main.cpp').read_text()
s=s.replace('BANANA_SATURN_LITE_NATIVE','BANANA_SATURN_SM7750_NATIVE').replace('BANANA_LITE_HALF','BANANA_SM7750_HALF').replace('Lite','SM7750')
s=s.replace("  const char *lease=getenv", "  if (argc==2 && !strcmp(argv[1],\"--sm7750-display-probe\")) return probe_pad();\n  const char *lease=getenv")
main.write_text(s)
sp.run([sys.executable,"fps-port.py",main],check=True)
shutil.copyfile(panel/'lite-surface.h',w/'lite-surface.h')
shutil.copyfile(ui/'sm7750-owner-test.h',w/'sm7750-owner-test.h')
s=guard.read_text()
s=s[:s.index('inline bool allowed()')] + (w/'session.h').read_text() + s[s.index('inline bool ready_path'):]
(w/'pirry-owner-test-guard.h').write_text('#include "pad.h"\n#include "display.h"\n#include "sm7750-owner-test.h"\n'+s)
flags=[i.split(' = ',1)[1] for i in (d/'flags.make').read_text().splitlines() if i.startswith('CXX_')]
link=shlex.split((d/'link.txt').read_text())
sp.run(link[:2]+shlex.split(' '.join(flags))+['-I'+str(build),'-std=c++17','-DBANANA_SM7750_OWNER_TEST','-I'+str(src/'yabause/src/retro_arena'),'-c',main,'-o',w/'main.o'],cwd=build,check=True)
link[link.index('-o')+1]=w/'yabasanshiro'
link[link.index('CMakeFiles/yabause-retro-arena.dir/main.cpp.o')]=w/'main.o'
sp.run(link,cwd=build,check=True)
print('PIRRY-LINK-PASS')

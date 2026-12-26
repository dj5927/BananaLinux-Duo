"""Add the standalone Dreamcast owner route on the Lab114 UI copy."""
import sys, hashlib
from pathlib import Path
src=Path(sys.argv[1])
main=src/'main.cpp'
caps=src/'sm7750-game-caps.h'
assert hashlib.sha256(main.read_bytes()).hexdigest()=='562a1328c915897c2cf5722fe6a396fef4f9632b614f06f920b5af2438993089'
assert hashlib.sha256(caps.read_bytes()).hexdigest()=='0981d8e10a9a2527f9ec17b41011b310a5f0c0e7bedc34534aa46e0c4a9f6bc2'
s=caps.read_text()
a=s.index('    if(system=="scummvm"')
b=s.index('    if(system=="psp"',a)
block=s[a:b].replace('scummvm','flycast').replace('system=="flycast"','system=="dreamcast"')
caps.write_text(s[:a]+block+s[a:])
s=main.read_text()
def change(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
change('const bool smOwner=smSaturn','const bool smDc=nativeEasy && gameSysId=="dreamcast" && sm7750caps::board(banana::detectBoard());\n        const bool smOwner=smDc || smSaturn')
change('if (!nativeControl || smPs2) return;', 'if (!nativeControl || smPs2 || smDc) return;')
change('if(smGame) panel=(nativeScumm ||','if(smGame) panel=((nativeEasy && sd.id=="dreamcast") || nativeScumm ||')
change('if(nativeScumm || sd.id=="saturn"','if(nativeScumm || sd.id=="dreamcast" || sd.id=="saturn"')
change('if(nativeScumm)setenv("BANANA_SCUMM_OWNER_TEST_SESSION"', 'if(sd.id=="dreamcast")setenv("BANANA_FLYCAST_OWNER_TEST_SESSION","sm7750-flycast-owner-test-v1",1);\n                        else if(nativeScumm)setenv("BANANA_SCUMM_OWNER_TEST_SESSION"')
change('if(smGame && nativeEasy && sd.id=="psp") {','''if(smGame && nativeEasy && sd.id=="dreamcast") {
                execl("/usr/libexec/banana/run-flycast","run-flycast",rom.c_str(),(char*)nullptr);
                _exit(126);
            }
            if(smGame && nativeEasy && sd.id=="psp") {''')
for name in ('dcBananaVmu','nativeDcDuo'):
    change('const bool '+name+'=sd.id','const bool '+name+'=!smGame && sd.id')
main.write_text(s)

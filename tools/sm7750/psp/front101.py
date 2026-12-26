"""Apply to a disposable Return95 SM frontend source tree before rebuilding."""
from pathlib import Path
import sys
from stage100 import checked

src = Path(sys.argv[1])
main = src/'main.cpp'
caps = src/'sm7750-game-caps.h'
s = checked(main,'43346aaf39698c5377e42dfae322cc073d8c112d9e6af8b09248fc387d0f7713').read_text()
h = checked(caps,'96432b3d240d63cf4f0044e70338dd1b7268ef26c5a43422c1db484397c18e18').read_text()
i = h.index('    if(system=="ps2"')
j = h.index('    if(system=="saturn"',i)
h = h[:i] + h[i:j].replace('ps2','psp') + h[i:]
for old,new,count in [
    ('smOwner=smSaturn || smPs2;', 'smOwner=smSaturn || smPs2 || (nativeEasy && gameSysId=="psp" && sm7750caps::board(banana::detectBoard()));',1),
    ('psp20 = sd.id=="psp"', 'psp20 = !smGame && sd.id=="psp"',1),
    ('(smGame && sd.id=="ps2")) easyPanel','(smGame && (sd.id=="ps2" || sd.id=="psp"))) easyPanel',1),
    ('sd.id=="saturn" || sd.id=="ps2"', 'sd.id=="saturn" || sd.id=="ps2" || sd.id=="psp"',2),
    ('else setenv("BANANA_SATURN_OWNER_TEST_SESSION"', 'else if(sd.id=="saturn")setenv("BANANA_SATURN_OWNER_TEST_SESSION"',1),
    ('if(smGame && nativeEasy && sd.id=="ps2") {', '''if(smGame && nativeEasy && sd.id=="psp") {
                execl("/usr/libexec/banana/run-psp","run-psp",rom.c_str(),(char*)nullptr);
                _exit(126);
            }
            if(smGame && nativeEasy && sd.id=="ps2") {''',1)]:
    if s.count(old)!=count:
        raise ValueError(old)
    s = s.replace(old,new)
main.write_text(s)
caps.write_text(h)

"""Apply once to an isolated copy of the Lab113 UI source."""
from pathlib import Path
from hashlib import sha256
import sys
src=Path(sys.argv[1])
main=src/'main.cpp'
caps=src/'sm7750-game-caps.h'
assert sha256(main.read_bytes()).hexdigest()=='7993c33c9e69cfdf1bcf3d680214aa4bef635b8911469bf6b6b6393d6f74da2c'
assert sha256(caps.read_bytes()).hexdigest()=='eb01062715f6abfa82e3b7142e38fbfde750fb09d9ed6a8ee28b3c58ede3ce58'
s=caps.read_text()
a=s.index('    if(system=="psp"')
b=s.index('    if(system=="ps2"',a)
block=s[a:b].replace('psp','scummvm').replace('st_size!=25','st_size!=29')
caps.write_text(s[:a]+block+s[a:])
s=main.read_text()
for old,new in [
    ('if(smGame) panel=(ra ||','if(smGame) panel=(nativeScumm || ra ||'),
    ('if(sd.id=="saturn" || sd.id=="ps2" || sd.id=="psp") {','if(nativeScumm || sd.id=="saturn" || sd.id=="ps2" || sd.id=="psp") {'),
    ('if(sd.id=="ps2")setenv("BANANA_PS2_OWNER_TEST_SESSION"', 'if(nativeScumm)setenv("BANANA_SCUMM_OWNER_TEST_SESSION","sm7750-scummvm-owner-test-v1",1);\n                        else if(sd.id=="ps2")setenv("BANANA_PS2_OWNER_TEST_SESSION"')]:
    assert s.count(old)==1,old
    s=s.replace(old,new)
main.write_text(s)

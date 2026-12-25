"""Apply only to disposable PS68 panel sources."""
from pathlib import Path
import sys
src=Path(sys.argv[1])
def edit(old,new):
    global s
    if s.count(old)!=1:raise ValueError(old)
    s=s.replace(old,new)
p=src/'main.cpp'
s=p.read_text()
edit('|| sd.id == "saturn")) || nativeDuck;', '|| sd.id == "saturn" || (smGame && sd.id=="ps2"))) || nativeDuck;')
edit('if(sd.id=="saturn") easyPanel=', 'if(sd.id=="saturn" || (smGame && sd.id=="ps2")) easyPanel=')
edit('panel=(ra || (nativeEasy && sd.id=="saturn"))','panel=(ra || (nativeEasy && (sd.id=="saturn" || sd.id=="ps2")))')
edit('if(sd.id=="saturn") {\n                        setenv("BANANA_BOARD"', 'if(sd.id=="saturn" || sd.id=="ps2") {\n                        setenv("BANANA_BOARD"')
edit('setenv("BANANA_SATURN_OWNER_TEST_SESSION"', '''if(sd.id=="ps2")setenv("BANANA_PS2_OWNER_TEST_SESSION","sm7750-ps2-owner-test-v1",1);
                        else setenv("BANANA_SATURN_OWNER_TEST_SESSION"''')
p.write_text(s)
p=src/'sm7750-game-caps.h'
s=p.read_text()
a=s.index('    if(system=="saturn" && run==')
b=s.index('\n    }',a)+6
old=s[a:b]
new=old.replace('saturn','ps2').replace('pirry','ps2').replace('st_size!=27','st_size!=25')
edit(old,new+'\n'+old)
p.write_text(s)
p=src/'main.cpp'
s=p.read_text()
anchor='            if(liteEasyRpg) execl('
edit(anchor,'''            if(smGame && nativeEasy && sd.id=="ps2") {
                execl("/usr/libexec/banana/run-ps2","run-ps2",rom.c_str(),(char*)nullptr);
                _exit(126);
            }
'''+anchor)
p.write_text(s)

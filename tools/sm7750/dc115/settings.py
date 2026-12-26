from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'settings.cpp'
assert sha256(p.read_bytes()).hexdigest()=='682d2aee681f0698a810fb87142f7acf202a9d39f4afde620c7a4c40c31d3499'
s=p.read_text()
a=s.index('            if(sm7750caps::board(board_()) && sm7750caps::gameRun("ps2"')
s=s[:a]+'''            if(sm7750caps::board(board_())) {
                bool ko=lang::current().code=="ko";
                const char* automatic=ko?"자동":"Auto";
                const char* on=ko?"켜기":"On";
                const char* off=ko?"끄기":"Off";
                const char* help=ko?"게임별 설정이 우선하며 다음 실행부터 적용됩니다.":"Per-game settings take priority on next launch.";
                if(sm7750caps::gameRun("dreamcast","/usr/libexec/banana/run-flycast %ROM%")) {
                    page("dreamcast","Dreamcast");
                    const auto sec=emulatorDefaultsSection("Dreamcast");
                    add(sec.c_str(),"screen",ko?"내부 해상도":"Internal resolution",help,df,"dreamcast.resolution",{automatic,"1x","2x","3x"},{"auto","1","2","3"});
                    add(sec.c_str(),"gamepad",ko?"프레임 건너뛰기":"Frame skipping",help,df,"dreamcast.frameskip",{automatic,off,"1","2"},{"auto","0","1","2"});
                    add(sec.c_str(),"screen",ko?"수직 동기화":"VSync",help,df,"dreamcast.vsync",{automatic,on,off},{"auto","on","off"});
                    add(sec.c_str(),"screen",ko?"FPS 표시":"Show FPS",help,df,"dreamcast.fps",{automatic,on,off},{"auto","on","off"});
                }
                if(sm7750caps::gameRun("scummvm","/usr/libexec/banana/run-scummvm %ROM%")) {
                    page("scummvm","ScummVM");
                    const auto sec=emulatorDefaultsSection("ScummVM");
                    add(sec.c_str(),"screen",ko?"화면비 보정":"Aspect ratio correction",help,df,"scummvm.aspect",{automatic,on,off},{"inherit","on","off"});
                    add(sec.c_str(),"screen",ko?"텍스처 필터링":"Texture filtering",help,df,"scummvm.filtering",{automatic,on,off},{"inherit","on","off"});
                    add(sec.c_str(),"screen",ko?"자막":"Subtitles",help,df,"scummvm.subtitles",{automatic,on,off},{"inherit","on","off"});
                }
            }
'''+s[a:]
a=s.index('if(system=="psp" || system=="dreamcast") {',s.index('Settings::rpgChoices('))
b=s.index('return result;',a)
part=s[a:b]
for name in ['PG_RPG_FONT_HINT','PG_RPG_FONT_SCALE']:
    part=part.replace('result.push_back({'+name,'if(!sharedDc) result.push_back({'+name)
part=part.replace('if(system=="dreamcast") result.push_back','if(system=="dreamcast" && !sharedDc) result.push_back')
s=s[:a]+'const bool sharedDc=system=="dreamcast" && sm7750caps::board(board_());\n        '+part+s[b:]
p.write_text(s)

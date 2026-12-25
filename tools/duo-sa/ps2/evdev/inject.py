"""Test-only edits to a disposable copy of BananaFront Family15."""
from pathlib import Path

src = Path("menu-ui/src")
h = src/"input.h"
s = h.read_text()
assert s.count("std::vector<Dev> devs;") == 1
h.write_text(s.replace("std::vector<Dev> devs;", """std::vector<Dev> devs;
    public:
        void addTestPad(int fd) {
            Dev d; d.fd=fd; d.builtinPad=true; d.stick=true; d.stickHalf[1]=100;
            devs.push_back(d);
        }
    private:"""))
p = src/"main.cpp"
s = p.read_text()
i = s.index("                f.type=InputEvent::PRESS;settings.rpgKeyEvent(f,action);", s.index("InputEvent f{}; f.key=Key::MENU; f.code=BTN_MODE;"))
j = s.index("                settings.gameRender();", i)
s = s[:i]+"""                int pipeFd[2];
                if(pipe2(pipeFd,O_NONBLOCK|O_CLOEXEC))return 2;
                Input replay;
                replay.addTestPad(pipeFd[0]);
                auto rawPad=[&](Key key){
                    bool stick=getenv("TEST_STICK")!=nullptr;
                    bool button=getenv("TEST_BUTTON")!=nullptr;
                    input_event ev[2]{};
                    ev[0].type=key==Key::DOWN && !button?EV_ABS:EV_KEY;
                    ev[0].code=key==Key::MENU?BTN_MODE:key==Key::DOWN?(button?BTN_DPAD_DOWN:stick?ABS_Y:ABS_HAT0Y):key==Key::A?BTN_EAST:BTN_SOUTH;
                    ev[1]=ev[0];ev[0].value=stick && !button && key==Key::DOWN?100:1;
                    if(write(pipeFd[1],ev,sizeof ev)!=sizeof ev)return false;
                    int edges=0;bool handled=false,bad=false;
                    replay.read(pipeFd[0],[&](const InputEvent& event){
                        bad|=event.key!=key || event.type!=(edges?InputEvent::RELEASE:InputEvent::PRESS);
                        handled|=settings.rpgKeyEvent(event,action);
                        bad|=action!=Settings::G_NONE;
                        ++edges;
                    });
                    return edges==2 && handled && !bad;
                };
                if(!rawPad(Key::MENU) || !settings.ownerPageOpen())return 2;
""" + s[j:]
i=s.index("                auto pad=[&](Key key)",i)
j=s.index('                if(sys=="ps2")',i)
s=s[:i]+"                auto pad=rawPad;\n"+s[j:]
k=s.index('                settings.gameClose();',i)
s=s[:k]+'                ::close(pipeFd[1]);\n'+s[k:]
p.write_text(s.replace("                InputEvent f{}; f.key=Key::MENU; f.code=BTN_MODE;\n", ""))

# Drive readiness through the same state machine as the live game panel.
s = p.read_text()
start = s.index("                    settings.ownerPs2Ready=false;", s.index("auto pad=rawPad;"))
end = s.index("                    if(!pad(Key::DOWN)||!pad(Key::DOWN)", start)
s = s[:start]+r'''                    banana::Armsx2OwnerMenu menu;
                    std::string sent;
                    if(!menu.request(100))return 2;
                    menu.tick(101,true,[&](const std::string& line){sent=line;return true;});
                    if(sent!="BANANA_MENU PAUSE 1\n")return 2;
                    for(auto reply:{"","BANANA_MENU PAUSE OK 2","BANANA_MENU RESUME OK 1"}){
                        menu.consume(reply,120);
                        settings.ownerPs2Ready=menu.editorOpen();
                        if(settings.ownerPs2Ready || !pad(Key::DOWN)||!pad(Key::A)||!settings.ownerPageOpen())return 2;
                    }
                    menu.consume("BANANA_MENU PAUSE OK 1",450);
                    settings.ownerPs2Ready=menu.editorOpen();
                    if(!settings.ownerPs2Ready)return 2;
''' + s[end:]
p.write_text(s)

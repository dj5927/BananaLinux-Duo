"""Run on a disposable copy after evdev/inject.py, before rebuilding."""
from pathlib import Path
p=Path('menu-ui/src/input.h')
s=p.read_text()
assert s.count('d.stickHalf[1]=100;')==1
p.write_text(s.replace('d.stickHalf[1]=100;', 'd.stickHalf[0]=d.stickHalf[1]=100;'))
p=Path('menu-ui/src/main.cpp')
s=p.read_text()
i=s.index('                    ev[0].type=key==Key::DOWN')
j=s.index('                    if(write(pipeFd',i)
s=s[:i]+'''                    const bool horizontal=key==Key::LEFT || key==Key::RIGHT;
                    const bool axis=!button && (horizontal || key==Key::DOWN);
                    ev[0].type=axis?EV_ABS:EV_KEY;
                    ev[0].code=horizontal?(axis?(stick?ABS_X:ABS_HAT0X):(key==Key::LEFT?BTN_DPAD_LEFT:BTN_DPAD_RIGHT)):
                        key==Key::MENU?BTN_MODE:key==Key::DOWN?(button?BTN_DPAD_DOWN:stick?ABS_Y:ABS_HAT0Y):key==Key::A?BTN_EAST:BTN_SOUTH;
                    ev[1]=ev[0];ev[0].value=axis?(stick?100:1)*(key==Key::LEFT?-1:1):1;
'''+s[j:]
a='if(!pad(Key::A) || (i<3 && !pad(Key::DOWN)))return 2;'
assert s.count(a)==1
s=s.replace(a,'''const char* keys[]={"ps2_resolution","ee_cycle_rate","ee_cycle_skip","turbo_speed"};
                        const char* second[]={"1.5","-1","1","2"};
                        auto value=[&](){return getConfValue(o.data+"/rpg-per-game.conf",rpg::key("ps2/Fixture.iso")+"."+keys[i],"");};
                        if(!pad(Key::RIGHT)||!pad(Key::RIGHT)||value()!=second[i]||
                           !pad(Key::LEFT)||(i<3 && !pad(Key::DOWN)))return 2;''')
a='if(!pad(Key::DOWN)||!pad(Key::DOWN)||!pad(Key::A))return 2;'
i=s.index(a,s.index('const char* second[]'))
s=s[:i]+a.replace('Key::A','Key::RIGHT')+'''
                    if(!pad(Key::LEFT)||getConfValue(o.data+"/rpg-per-game.conf",rpg::key("ps2/Fixture.iso")+".ps2_output","")!="640x360"||!pad(Key::RIGHT))return 2;'''+s[i+len(a):]
p.write_text(s)

"""Inject assertions only into the disposable 129 replay tree."""
from pathlib import Path
p=Path('src/main.cpp')
s=p.read_text()
anchor='''                    if(!pad(Key::B)||!pad(Key::DOWN)||!pad(Key::A))return 2;'''
if s.count(anchor)!=1:
    raise ValueError('unexpected PS2 fixture')
s=s.replace(anchor,'''                    // Starting on turbo, switch to a different option by touch.
                    const auto file=o.data+"/rpg-per-game.conf";
                    const char* keys[]={"ps2_resolution","ee_cycle_rate","ee_cycle_skip","turbo_speed"};
                    const char* second[]={"1.5","-1","1","2"};
                    for(int i=0;i<4;++i){
                        auto value=[&](){return getConfValue(file,rpg::key("ps2/Fixture.iso")+"."+keys[i],"");};
                        const auto before=value();
                        if(tap(55,220+34*i)!=Settings::G_NONE || value()!=second[i])return 2;
                        // Cancelling a drag across two rows must not redirect LEFT.
                        settings.gameTouch(55*k,118*k,true);
                        settings.gameTouch(55*k,152*k,false);
                        if(!pad(Key::LEFT)||value()!=before){
                            logf("FAIL PS2 touch then pad row=%d got=%s",i,value().c_str());return 2;
                        }
                    }
                    logf("PASS PS2 touch and pad focus");
'''+anchor)
# Restore the starting focus for the legacy horizontal and golden-image checks.
for coord,row in [('250','4'),('319','sys=="duckstation"?3:6')]:
    key='if(tap(55,'+coord+')' if coord=='250' else 'for(int y:{250,285,319})'
    start=s.index(key,s.index('logf("PASS PS2 pending evdev chords")'))
    anchor='                    settings.gameRender();'
    pos=s.index(anchor,start)
    s=s[:pos]+'                    if(!std::getenv("OLD_FOCUS"))for(int n='+row+';n>0;--n)if(!pad(Key::UP))return 2;\n'+s[pos:]
# Match the production sign convention for the new UP events.
for old,new in [
    ("horizontal || key==Key::DOWN","horizontal || key==Key::UP || key==Key::DOWN"),
    ("key==Key::DOWN?(button?BTN_DPAD_DOWN:",
     "key==Key::UP?(button?BTN_DPAD_UP:stick?ABS_Y:ABS_HAT0Y):key==Key::DOWN?(button?BTN_DPAD_DOWN:"),
    ("(key==Key::LEFT?-1:1)","(key==Key::LEFT || key==Key::UP?-1:1)"),
]:
    if s.count(old)!=1:
        raise ValueError(old)
    s=s.replace(old,new)
p.write_text(s)

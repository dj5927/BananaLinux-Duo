"""Unify SA touch, confirm and horizontal setting cycles on 125/127 sources."""
import hashlib
from pathlib import Path
import sys

src = Path(sys.argv[1])
panel = src/'settings_gamepanel.cpp'
header = src/'settings.h'
if hashlib.sha256(panel.read_bytes()).hexdigest() != '7e65375f1030d162d9d3bb8dc840f94f1623ea4d87a0c2828d90b7897aac0b12':
    raise ValueError('unexpected game panel')
h = header.read_text()
decl = '        void ownerPadDetached(){'
if h.count(decl) != 1:
    raise ValueError('unexpected settings header')
h = h.replace(decl,'        void stepGameOption(int index, bool reverse);\n'+decl)
s = panel.read_text()
a = s.index('                    if(gProjectKey.empty() || hit>=3+lite_video::count(gSysId))')
b = s.index('                }\n                const ch', a)
s = s[:a]+'''                    stepGameOption(hit-3,false);
                    return G_NONE;
'''+s[b:]
a = s.index('                } else if(gSysId=="ps2" && !gProjectKey.empty() &&')
b = s.index('                } else if(page==2 && gSaRow==1',a)
s = s[:a]+'''                } else if(page==3 && (ev.key==Key::LEFT || ev.key==Key::RIGHT)){
                    stepGameOption(gSaRow-3,ev.key==Key::LEFT);
                } else if(page==1 && gSysId=="ps2" && gSaRow==2 && !gProjectKey.empty() &&
                          (ev.key==Key::LEFT || ev.key==Key::RIGHT)){
                    const auto id=rpg::key(gProjectKey)+".ps2_output";
                    const auto v=perGame("rpg-per-game.conf",id);
                    setPerGame("rpg-per-game.conf",id,v=="960x540"?"640x360":"960x540");
'''+s[b:]
a = s.index('Settings::GameAction Settings::gameTouch(')
method = '''void Settings::stepGameOption(int index, bool reverse)
    {
        if(gProjectKey.empty() || index<0 || index>=lite_video::count(gSysId))return;
        const bool sat=gSysId=="saturn";
        const char *satKeys[]={"resolution","frameskip","compute","interlace"};
        const char *satDefaults[]={"3","off","on","off"};
        if(sat && index>=4)return;
        auto opt=lite_video::option(gSysId,index);
        const std::string key=sat?satKeys[index]:opt.key;
        const auto id=rpg::key(gProjectKey)+"."+key;
        auto value=perGame("rpg-per-game.conf",id);
        if(value.empty())value=getConfValue(data+"/emulator-defaults.conf",gSysId+"."+key,
                                            sat?satDefaults[index]:opt.fallback);
        auto advance=[&](const std::string& v)->std::string{
            if(!sat)return opt.next(v);
            if(index==0)return v=="3"?"2":v=="2"?"1":"3";
            return v=="on"?"off":"on";
        };
        auto next=advance(value);
        if(reverse){
            // 'auto' is outside some cycles. In that case use the last
            // explicit choice instead of writing unsupported values.
            auto prev=next;
            for(int i=0;i<4;++i){
                auto after=advance(prev);
                if(after==value || after==next){next=prev;break;}
                prev=after;
            }
        }
        setPerGame("rpg-per-game.conf",id,next);
    }

    '''
panel.write_text(s[:a]+method+s[a:])
header.write_text(h)

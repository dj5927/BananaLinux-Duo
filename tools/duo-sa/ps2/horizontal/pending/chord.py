"""Patch the Pad82 BananaFront panel, optionally instrumenting its Lite replay."""
from pathlib import Path
import sys

def replace(path,old,extra):
    source=path.read_text()
    if source.count(old)!=1 or extra in source:
        raise ValueError(path)
    path.write_text(source.replace(old,extra+old))

root=Path(sys.argv[1])
if sys.argv[2:] == ['test']:
    replace(root/'main.cpp','                    if(!pad(Key::DOWN)||!pad(Key::RIGHT)||settings.saQuickSlot()!=3||', '''                    f.type=InputEvent::PRESS;
                    if(!settings.rpgKeyEvent(f,action))return 2;
                    for(auto k:{Key::RIGHT,Key::LEFT,Key::R,Key::L,Key::START}){
                        if(!pad(k)||settings.saQuickSlot()!=3){
                            logf("FAIL PS2 pending chord key=%d slot=%d",int(k),settings.saQuickSlot());
                            return 2;
                        }
                    }
                    f.type=InputEvent::RELEASE;
                    settings.rpgKeyEvent(f,action);
                    if(!settings.ownerPageOpen())return 2;
                    logf("PASS PS2 pending chords");
''')
elif not sys.argv[2:]:
    replace(root/'settings_gamepanel.cpp','            if(!gRpgFHeld)return false;', '''            // During the pause handshake a second F chord must not change
            // slots or issue a VM command. F+X may still dismiss this page.
            if(gRpgFHeld && gRpgPage && !ownerPs2Ready && ev.key!=Key::X)return true;
''')
else:
    raise SystemExit("usage: chord.py SRC [test]")

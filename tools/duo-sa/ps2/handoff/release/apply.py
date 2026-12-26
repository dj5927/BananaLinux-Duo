from pathlib import Path
import sys,shutil
root=Path(sys.argv[1])
main=root/'main.cpp'
src=main.read_text()
def edit(a,b):
    global src
    if src.count(a)!=1: raise ValueError(a)
    src=src.replace(a,b)
edit('banana::Armsx2OwnerMenu ps2Menu;', 'banana::Armsx2OwnerMenu ps2Menu;\n        banana::Ps2Release ps2Release;')
edit('if (!settingsView.rpgKeyEvent(ev,a)) return false;', '''const int button=ev.code?ev.code:-(int(ev.key)+1);
            if(ev.type==InputEvent::RELEASE)ps2Release.release(button,nowMs());
            const bool openBefore=ps2Menu.editorOpen() && settingsView.ownerPageOpen();
            if (!settingsView.rpgKeyEvent(ev,a)) return false;
            if(openBefore && ev.type==InputEvent::PRESS && !settingsView.ownerPageOpen())
                ps2Release.dismiss(button,nowMs());''')
edit('if(!opened && ps2Menu.busy())ps2Menu.close(t);','''if(opened)ps2Release.reset();
                    if(!opened && ps2Menu.busy() && !ps2Release.waiting(t))ps2Menu.close(t);''')
edit('ps2Menu.busy() && !ps2Menu.editorOpen() && !ps2Menu.recovery();','ps2Menu.busy() && (!ps2Menu.editorOpen() || ps2Release.pending()) && !ps2Menu.recovery();')
header=root/'ps2-release.h'
if header.exists():raise ValueError(header)
shutil.copyfile(Path(__file__).with_name(header.name),header)
temp=main.with_suffix('.new89')
temp.write_text('#include "ps2-release.h"\n'+src)
temp.replace(main)

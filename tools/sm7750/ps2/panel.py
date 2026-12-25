"""Add the PS2 status handshake to a disposable Lab67 UI. No launch admission."""
from pathlib import Path
import shutil
import sys

sm,lite=map(Path,sys.argv[1:])
target=sm/'main.cpp'
s=target.read_text()
reference=(lite/'main.cpp').read_text()
def change(old,new,count=1):
    global s
    if s.count(old)!=count:
        raise ValueError(old)
    s=s.replace(old,new)

start=reference.index('if(ownerExitOnly && gameSysId=="ps2"){')
anchor='if ((gameSysId=="mkxp" || nativeEasy) && t>=nextStatus) {'
block=reference[start:reference.index(anchor,start)]
block=block.replace('if(ownerExitOnly && gameSysId=="ps2")','if(smPs2)').replace(
    'readStatus(launchStatusPath,reply)','readStatus(launchStatusPath,reply,1000)')
if 'readStatus(launchStatusPath,reply,1000)' not in block:
    raise ValueError('unexpected Lite handshake')
change(anchor,block+anchor)
change('const bool nativeControl=nativeRpg || nativePort || nativeEasy;', '''const bool smPs2=nativeEasy && gameSysId=="ps2" && sm7750caps::board(banana::detectBoard());
        const bool smOwner=smSaturn || smPs2;
        banana::Armsx2OwnerMenu ps2Menu;
        const bool nativeControl=nativeRpg || nativePort || nativeEasy;''')
change('!smSaturn','!smOwner',2)
change('if(smSaturn &&','if(smOwner &&',3)
change('if(smSaturn) {','if(smOwner) {')
change('settingsView.gameOwnerExitOnly(smSaturn);','''settingsView.gameOwnerExitOnly(smOwner);
            settingsView.ownerPs2Ready=!smPs2;''')
change('if (!nativeControl) return;\n\t\t\tconst bool pause=smSaturn','if (!nativeControl || smPs2) return;\n\t\t\tconst bool pause=smSaturn')
wait='dualFbneo.allocated() ? 5 : (compLink.waiting() ? 10 : (volume && volume->active(t) ? 33 : 100))'
change('if (poll(fds, nf, '+wait+') <= 0)',f'''const int normalWait={wait};
            const bool ps2Pending=smPs2 && ps2Menu.busy() && !ps2Menu.editorOpen() && !ps2Menu.recovery();
            if (poll(fds, nf, ps2Pending ? std::min(normalWait,12) : normalWait) <= 0)''')
shutil.copyfile(lite/'armsx2-owner-menu.h',sm/'armsx2-owner-menu.h')
target.write_text('#include "armsx2-owner-menu.h"\n'+s)

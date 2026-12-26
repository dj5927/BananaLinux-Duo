from pathlib import Path
import hashlib
import shutil
import sys


def apply(s,dest):
    shutil.copyfile(Path(__file__).with_name('menu-pad.h'),dest/'menu-pad.h')
    for before,after in [
        ('static void BananaOwnerPollCPU()', """#include "menu-pad.h"
static OwnerMenuPad menuPad;
static bool ownerPadInstalled=false;
static void BananaOwnerPollCPU()"""),
        ('InputManager::ReloadDevices();', """#if defined(BANANA_OWNER_ARMSX2_PRIVATE_TEST)
    if (!InputManager::HasHook()) {
        InputManager::SetHook([](InputBindingKey key, float value) {
            return menuPad.filter(key,value);
        });
        ownerPadInstalled=true;
    }
#endif
    InputManager::ReloadDevices();"""),
        ('if(req.op==Op::Pause) {', """if(req.op==Op::Pause) {
        if(!ownerPadInstalled || !InputManager::HasHook()){answer("blocked");return;}"""),
        ('ownerPaused=VMManager::GetState()==VMState::Paused;', """ownerPaused=VMManager::GetState()==VMState::Paused;
            if(ownerPaused)menuPad.enter();"""),
        ('VMManager::SetPaused(false);', """// Consume queued menu events while the filter still owns the pad.
            InputManager::PollSources();
            VMManager::SetPaused(false);"""),
        ('if(VMManager::GetState()==VMState::Running)ownerPaused=false;', """if(VMManager::GetState()==VMState::Running){
                menuPad.leave();
                ownerPaused=false;
            }""")]:
        if s.count(before)!=1:
            raise ValueError(before)
        s=s.replace(before,after)
    return s


if __name__=='__main__':
    path=Path(sys.argv[1])
    s=path.read_text()
    if hashlib.sha256(s.encode()).hexdigest()!='e89a580c1cb830b128b3a33d7ae09b4dd6f65c2b3191c3a613bcdb64ae974ebd':
        raise ValueError('expected PS31 copy')
    path.write_text(apply(s,path.parent))

from pathlib import Path
import hashlib,sys,shutil

root=Path(sys.argv[1])
pins={
    'lite': ('d7ebd2e71b95af4ada0fc5de8f0a3d4791d58f61c1caa248c4d1190bb0b2f107',
             'b6771e69a9fadca0f55e9e23732d04eedf45e0fe46fa21be52bbcb1f4d176116',0),
    'shared': ('0e7ee585600392a9f1fe371b341f123d4e9d016ba828e61631babb023cd87021',
               '1c8fdefe42f565ac7e063ce9a409912ccc3cfb035e6c0e08b3f32c7e451f41ca',1000)}
mp,pp,uid=pins[sys.argv[2]]
def read(name,pin):
    p=root/name
    if hashlib.sha256(p.read_bytes()).hexdigest()!=pin:
        raise ValueError(name)
    return p,p.read_text()
main,m=read("main.cpp",mp)
panel,p=read("settings_gamepanel.cpp",pp)
before='if(opened && !ps2Menu.busy())ps2Menu.request(t);'
helptext='compactStandaloneHelp(!ownerPs2Ready?'
assert m.count(before)==1 and p.count(helptext)==1
shutil.copyfile(Path(__file__).with_name('ps2-start.h'),root/'ps2-start.h')
main.write_text('#include "ps2-start.h"\n'+m.replace(before,
    f'banana::requestPs2Editor(ps2Menu,opened,t,launchStatusPath,{uid});'))
panel.write_text(p.replace(helptext,'''compactStandaloneHelp(gSysId=="ps2" && !ownerPs2Ready && !(gOwnerSaCaps&owner_sa::Save)?
                (ko?"게임 준비 중   ↑↓ 이동   B 취소":"Starting game   Up/Down move   B cancel"):
                !ownerPs2Ready?'''))

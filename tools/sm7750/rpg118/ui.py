"""Transform a separate Lab116 UI copy. Leave Lite's checks unchanged."""
import sys, hashlib
from pathlib import Path
src=Path(sys.argv[1])
def edit(name,digest,changes):
    p=src/name
    assert hashlib.sha256(p.read_bytes()).hexdigest()==digest
    s=p.read_text()
    for before,after in changes:
        assert s.count(before)==1,before
        s=s.replace(before,after)
    p.write_text(s)
p=src/'sm7750-game-caps.h'
s=p.read_text()
a=s.index('    if(system=="scummvm"')
b=s.index('    if(system=="psp"',a)
block=s[a:b]
edit(p.name,'d24d24f92bd2ef154ff18eed84513acfd1893b880c098301016b5bb408f35b25',[
    (block,block.replace('scummvm','easyrpg')+block)])
edit('duo-easyrpg-owner.h','b69cce7fcf4fb8db746098f9ca0a114cd936175da25e16d513b62d2bf96c8273',[
    ('acknowledged(pid_t pid,bool paused)','acknowledged(pid_t pid,bool paused,uid_t owner=0)'),
    ('s.st_uid==0&&(s.st_mode&0777)==0600','s.st_uid==owner&&s.st_nlink==1&&(s.st_mode&0777)==0600')])
edit('main.cpp','3e5da03e7d78484dd204b140beda950d830b2051afc535169bea5a50cc4b8fb3',[
    ('const bool liteEasyRpg=gameSysId=="easyrpg" && banana::detectBoard()=="duolite";',
     'const bool sharedRpg=gameSysId=="easyrpg" && sm7750caps::board(banana::detectBoard());\n        const bool liteEasyRpg=sharedRpg || (gameSysId=="easyrpg" && banana::detectBoard()=="duolite");'),
    ('duo_easyrpg::acknowledged(pid,pauseApplied)','duo_easyrpg::acknowledged(pid,pauseApplied,sharedRpg?1000:0)'),
    ('const bool liteEasyRpg=sd.id=="easyrpg"', 'const bool sharedRpg=smGame && sd.id=="easyrpg";\n        const bool liteEasyRpg=sd.id=="easyrpg"'),
    ('if(smGame) panel=((', 'if(smGame) panel=(sharedRpg || ('),
    ('if(liteEasyRpg) setenv("BANANA_DUO_EASYRPG_SESSION"', 'if(sharedRpg) setenv("BANANA_DUO_EASYRPG_SESSION","sm7750-easyrpg-owner-v1",1);\n            else if(liteEasyRpg) setenv("BANANA_DUO_EASYRPG_SESSION"'),
    ('if(liteEasyRpg) {unlink((pausePath+".ack").c_str());unlink((pausePath+".ack.new").c_str());}\n\t\t\t\tsetenv', 'if(liteEasyRpg || sharedRpg) {unlink((pausePath+".ack").c_str());unlink((pausePath+".ack.new").c_str());}\n\t\t\t\tsetenv'),
    ('if(nativeScumm || sd.id=="dreamcast"', 'if(sharedRpg || nativeScumm || sd.id=="dreamcast"'),
    ('if(liteEasyRpg) execl(','''if(sharedRpg) {
                execl("/usr/libexec/banana/run-easyrpg","run-easyrpg","easyrpg",rom.c_str(),(char*)nullptr);
                _exit(126);
            }
            if(liteEasyRpg) execl(''')])
edit('settings.cpp','c61f294e84f24b43d5c6201870c295ce1050d3332e190c48f8d24e31da97e290',[
    ('if(sm7750caps::board(board_())) return sm7750caps::system(system);',
     'if(sm7750caps::board(board_())) {\n            if(system=="easyrpg")return sm7750caps::gameRun(system,"/usr/libexec/banana/run-easyrpg %ROM%");\n            return sm7750caps::system(system);\n        }')])

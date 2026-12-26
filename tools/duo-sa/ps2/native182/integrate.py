from pathlib import Path
import hashlib,shlex,subprocess as sp
def integrate(src,cwd,cm,args,flags,out):
    kind=out.name
    old=(Path('perf-pair')/('lite2' if kind=='lite' else 'sm2')).resolve()
    pin={'lite':'ff99926aa7b383cb2f9432793b32798c729620bc668f4a7af815b26e83cf28de','shared':'a594fa20eca0f53c4c6c05c0e49ed8d501c4e974bad0bc8c136b309491ef30da'}
    p=old/'Main.cpp'
    if hashlib.sha256(p.read_bytes()).hexdigest()!=pin[kind]:raise ValueError(p)
    s=p.read_text()
    for a,b in [
        ('static OwnerMenuPad menuPad;', '''#include "menu.h"
static OwnerMenuPad menuPad;
static banana_game_ini::Menu gameEdits;
static constexpr auto gameSettingsPath="/data/banana/rpg-per-game.conf";'''),
        ('if(ownerPaused)menuPad.enter();','''if(ownerPaused){
                menuPad.enter();
                gameEdits.begin(gameSettingsPath,std::getenv("BANANA_GAME_KEY"),
                    VMManager::GetSerialForGameSettings(),VMManager::GetDiscCRC());
            }'''),
        ('// Consume queued menu events','''if(!gameEdits.finish(gameSettingsPath,VMManager::GetSerialForGameSettings(),VMManager::GetDiscCRC()))
                Console.Error("PS2: native game settings not saved");
            // Consume queued menu events''')]:
        if s.count(a)!=1:raise ValueError(a)
        s=s.replace(a,b)
    (out/'Main.cpp').write_text(s)
    sp.run([*args[:2],*flags,'-ffile-prefix-map='+str(out)+'=/banana/native182/'+kind,'-DBANANA_OWNER_ARMSX2_PRIVATE_TEST=1','-I'+str(Path(__file__).resolve().parent),'-I'+str(old),'-I'+str(src/'pcsx2-sdl'),'-include',cm/'cmake_pch.hxx','-c',out/'Main.cpp','-o',out/'Main.o'],cwd=cwd,check=True)
    args[args.index('CMakeFiles/pcsx2-sdl.dir/Main.cpp.o')]=str(out/'Main.o')
    digest=hashlib.sha256((old/"libpcsx2.a").read_bytes()).hexdigest()
    if digest!={"lite":"cc2bd6cf36c2b6ff175cf27f7f87625466730fc1344f607521210939967c2d54","shared":"2834a1bcf053d45bc850c7de0dbd990eec96a4b0a78054b8ddc1f4554cf08203"}[kind]:raise ValueError("engine archive")
    libs=[i for i,item in enumerate(args) if item.endswith('/libpcsx2.a')]
    if not libs:raise ValueError('missing engine archive')
    for i in libs:args[i]=str(old/'libpcsx2.a')
    args[args.index('-o')+1]=out/'armsx2-sdl'
    args.append("-Wl,--build-id=sha1,-Map="+str(out/"engine.map"))
    sp.run(args,cwd=cwd,check=True)
    args.pop()
    sp.run([src.parents[1]/"host/bin/aarch64-linux-strip","--strip-unneeded",out/"armsx2-sdl"],check=True)

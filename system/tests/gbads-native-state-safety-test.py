#!/usr/bin/env python3
"""Compile actual patched GBADS native state guard helpers without SDL/ROM."""
from pathlib import Path
import subprocess,sys,tempfile

src=Path(sys.argv[1]).resolve(strict=True)
s=(src/"src/game.c").read_text()
a=s.index("static bool lite_native_state_path(");b=s.index("\n#endif\nstatic bool state_load(",a)
guards=s[a:b]
a=s.index("static bool lite_native_paths(");b=s.index("\n#endif\nenum GameExit game_run(",a)
paths=s[a:b]
assert s.count("if(!lite_native_paths(c,rom))")==2
assert s.index("if(!lite_native_state_path(path))") < s.index("stateLoadKind = emu_state_file_kind")
assert s.index("if(!lite_native_state_origin") < s.index("bool ok = emu_state_load_file")
assert "bool autoLoadNow = false;" in s
assert '#ifndef GBADS_BANANA_DUOLITE_COMPILE_ONLY\n\tROW(PG_SPEED, "auto_load");' in s

pre=r'''
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#include <stdio.h>
#include <limits.h>
#include <sys/stat.h>
#include <unistd.h>
#include <assert.h>
typedef enum {STATE_FILE_NONE,STATE_FILE_MGBA,STATE_FILE_RETROARCH,STATE_FILE_OTHER_CORE} StateFileKind;
typedef struct {char quick[1024],slot[10][1024],autoState[1024];} GamePaths;
typedef struct {char loadState[1024],inputScript[1024],saveDir[1024],saveExt[1024],saveFrom[1024],stateDir[1024],stateFolder[1024];bool autoLoad;} Config;
static GamePaths gp;
static char patchHandoff[1100];
static int admits;
static bool file_exists(const char*p){return access(p,F_OK)==0;}
static bool emu_lite_save_admit(const char*rom,const char*path){
    ++admits;
    return !strcmp(rom,"/data/roms/gba/게임.gba")&&!strcmp(path,"/data/saves/gba/게임.srm");
}
'''
tests=r'''
static void write_new(const char*p){FILE*f=fopen(p,"wb");assert(f);assert(fputs("synthetic fixture",f)>=0);assert(!fclose(f));}
int main(int argc,char**argv){
    assert(argc==2);assert(chdir(argv[1])==0);
    snprintf(gp.quick,sizeof gp.quick,"%s/quick.state",argv[1]);
    snprintf(gp.slot[0],sizeof gp.slot[0],"%s/manual.state",argv[1]);
    snprintf(gp.autoState,sizeof gp.autoState,"%s/auto.state",argv[1]);
    write_new(gp.quick);write_new(gp.slot[0]);write_new(gp.autoState);
    assert(lite_native_state_path(gp.quick));assert(lite_native_state_path(gp.slot[0]));
    assert(!lite_native_state_path(gp.autoState));assert(!lite_native_state_path("foreign.state"));
    assert(!unlink(gp.quick));assert(!symlink(gp.slot[0],gp.quick));assert(!lite_native_state_path(gp.quick));
    assert(!unlink(gp.quick));assert(!link(gp.slot[0],gp.quick));assert(!lite_native_state_path(gp.quick));assert(!lite_native_state_path(gp.slot[0]));
    assert(!unlink(gp.quick));assert(lite_native_state_path(gp.slot[0]));
    assert(lite_native_state_origin(STATE_FILE_MGBA,true,true,0x1234,0x1234));
    assert(lite_native_state_origin(STATE_FILE_RETROARCH,true,true,0x1234,0x1234));
    assert(!lite_native_state_origin(STATE_FILE_RETROARCH,false,true,0x1234,0x1234));
    assert(!lite_native_state_origin(STATE_FILE_MGBA,true,false,0,0));
    assert(!lite_native_state_origin(STATE_FILE_MGBA,true,true,0x1234,0x1235));
    assert(!lite_native_state_origin(STATE_FILE_OTHER_CORE,true,true,0x1234,0x1234));
    Config c={.autoLoad=true};strcpy(c.saveFrom,"legacy");
    assert(lite_native_paths(&c,"/data/roms/gba/게임.gba"));assert(!c.autoLoad);
    assert(!strcmp(c.saveDir,"/data/saves/gba")&&!strcmp(c.saveExt,"srm")&&!c.saveFrom[0]);
    assert(!strcmp(c.stateDir,"/data/states/gba/gbads/native")&&!strcmp(c.stateFolder,"gbads"));
    c.autoLoad=true;assert(lite_native_paths(&c,"/data/roms/gba/게임.gba"));assert(!c.autoLoad);
    assert(admits==2);
    strcpy(c.loadState,gp.slot[0]);assert(!lite_native_paths(&c,"/data/roms/gba/게임.gba"));assert(admits==2);
    c.loadState[0]=0;strcpy(c.inputScript,"script");assert(!lite_native_paths(&c,"/data/roms/gba/게임.gba"));assert(admits==2);
    c.inputScript[0]=0;snprintf(patchHandoff,sizeof patchHandoff,"%s/handoff.state",argv[1]);write_new(patchHandoff);
    assert(!lite_native_paths(&c,"/data/roms/gba/게임.gba"));assert(admits==2);
    assert(file_exists(patchHandoff)&&file_exists(gp.autoState)&&file_exists(gp.slot[0]));
    puts("PASS native GBADS startup state/patch handoff refusal, auto-resume disabled even after game override, private slot/tag/CRC and symlink/hardlink denial. No state deleted.");
    return 0;
}
'''
with tempfile.TemporaryDirectory(prefix="gbads-native-state-") as d:
    d=Path(d);c=d/"fixture.c";exe=d/"fixture"
    c.write_text(pre+guards+"\n"+paths+tests)
    subprocess.run(["cc","-std=gnu11","-O2","-Wall","-Wextra","-Werror",str(c),"-o",str(exe)],check=True)
    subprocess.run([str(exe),str(d)],check=True)

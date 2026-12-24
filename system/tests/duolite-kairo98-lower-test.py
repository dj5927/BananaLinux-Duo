#!/usr/bin/env python3
"""Use the actual lower menu geometry/tile filter with controlled settings fields."""
from pathlib import Path
import subprocess,tempfile
repo=Path(__file__).resolve().parents[2]
s=(repo/"ui/src/settings_gamepanel.cpp").read_text()
def fn(start):
    i=s.index(start);b=s.index("{",i);j=b+1;d=1
    while d:
        if s[j]=="{":d+=1
        elif s[j]=="}":d-=1
        j+=1
    return s[i:j]
head=r'''
#include <cassert>
#include <cstdio>
#include <string>
#include <linux/input.h>
#include "pc98_touch.h"
namespace banana {
struct VKey {const char* label;int code;};
static VKey VK_SYM[40]{};
constexpr int PanelSymbolToggle=-16,PanelSymbolButton=pc98::count,PanelTouchMode=-17;
struct Settings {
 bool gNoStates=false,gTouch=true; void *vkbd=(void*)1,*vmouse=(void*)1; std::string gSysId="pc98";
 bool combinedTile()const{return true;}
 int gameTileIds(int*)const;
};
'''
tail=r'''
}
int main(){
 using namespace banana;
 Settings s;int ids[7];assert(s.gameTileIds(ids)==6 && ids[0]==0 && ids[1]==1);
 s.gNoStates=true;assert(s.gameTileIds(ids)==4 && ids[0]==2 && ids[1]==3 && ids[2]==4 && ids[3]==5);
 for(int i=0;i<pc98::count;i++){
    auto normal=combinedKey(i,false,true,false,false,false),k=combinedKey(i,false,true,false,false,true);
    if(normal.key==pc98::Save || normal.key==pc98::Load)assert(k.w==0 && normal.w>0);
    else if(normal.key==pc98::Menu || normal.key==pc98::Speed)assert(k.w==308 && normal.w==152);
    else assert(k.x==normal.x && k.y==normal.y && k.w==normal.w && k.key==normal.key);
 }
 puts("PASS actual Kairo lower tiles and geometry; all keyboard/pointer keys unchanged");
}
'''
with tempfile.TemporaryDirectory(prefix="kairo-lower-") as td:
    d=Path(td);cpp=d/"test.cpp";cpp.write_text(head+fn("int Settings::gameTileIds(int* ids) const")+"\n"+fn("pc98::Key combinedKey(")+tail)
    subprocess.run(["c++","-std=c++17","-I"+str(repo/"ui/src"),str(cpp),"-o",str(d/"test")],check=True)
    subprocess.run([str(d/"test")],check=True)

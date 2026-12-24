#!/usr/bin/env python3
"""Compile exact patched Player event method against controlled fixture interfaces."""
import argparse
from pathlib import Path
import subprocess,tempfile
p=argparse.ArgumentParser()
p.add_argument("--player-source",type=Path,required=True)
p.add_argument("--cxx",required=True)
p.add_argument("--qemu",default="")
a=p.parse_args()
source=(a.player_source/"src/platform/sdl/sdl2_ui.cpp").read_text()
fn=source[source.index("bool Sdl2Ui::ProcessEvents()"):source.index("void Sdl2Ui::SetScalingMode")]
head='#include <cassert>\n#include <cstdio>\n#include <vector>\n#include <string>\nstruct SDL_Event {int type;};\nenum {SDL_QUIT=1,SDL_CONTROLLERDEVICEADDED=2,SDL_CONTROLLERDEVICEREMOVED=3};\nstatic bool parent_mode=true,marker=true,hud=true;\nstatic int delays=0,pauses=0,resumes=0,redraws=0,resets=0;\nstatic std::vector<bool> acks;\nstatic int SDL_PollEvent(SDL_Event*) {return 0;}\nstatic void SDL_Delay(int){++delays;if(delays==2)marker=false;}\nnamespace Player {bool exit_flag=false, reset_flag=false;void Pause(){++pauses;}void Resume(){++resumes;}}\nnamespace Output {void Debug(const char*){}}\nnamespace banana_sa {\nenum Command{None,TogglePause,Reset,Quit};\nclass Channel {public:Command next(){if(!parent_mode && (delays==0||delays==2))return TogglePause;return None;}};\nbool requestRestart(){return false;}\nstruct DuoParent {\n bool enabled()const{return parent_mode;} bool paused()const{return marker;}\n bool acknowledge(bool state){acks.push_back(state);return true;}\n bool hudChanged(){bool v=hud;hud=false;return v;}\n};\n}\nstruct Sdl2Ui {\n  bool main_surface=true,sdl_renderer=true,sdl_texture_game=true;\n  bool ProcessEvents();void ProcessEvent(SDL_Event&){} void ResetKeys(){++resets;}\n  void UpdateDisplay(){++redraws;}\n};\n'
tail='\nint main(int argc,char**) {\n parent_mode=argc==1;\n Sdl2Ui ui; assert(ui.ProcessEvents());\n assert(pauses==1 && resumes==1 && delays==2);\n if(parent_mode) {assert(acks.size()==2 && acks[0] && !acks[1]);assert(redraws==1);assert(resets>=2);}\n else {assert(acks.empty() && redraws==0);}\n puts(parent_mode?"PASS exact Player marker pause/resume, ack and owner HUD redraw":"PASS inherited non-Lite FIFO toggle unchanged");\n}\n'
with tempfile.TemporaryDirectory(prefix="easyrpg-loop-") as t:
    d=Path(t);src=d/"fixture.cpp";src.write_text(head+fn+tail)
    flags=["-static","-mcpu=cortex-a73"] if a.qemu else ["-fsanitize=undefined"]
    exe=d/"fixture"
    subprocess.run([a.cxx,"-std=c++17","-O1",*flags,str(src),"-o",str(exe)],check=True)
    run=[a.qemu,"-cpu","cortex-a72",str(exe)] if a.qemu else [str(exe)]
    subprocess.run(run,check=True)
    subprocess.run(run+["legacy"],check=True)

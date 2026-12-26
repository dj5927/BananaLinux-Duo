"""Run actual Lab95 return branches with a clock and display test double."""
from pathlib import Path
import subprocess as sp
import sys
import tempfile

s=(Path(sys.argv[1])/'src/main.cpp').read_text()
def section(begin,end):
    start=s.index(begin)
    return s[start:s.index(end,start)]
initial=section('if (duoUiPacing) {\n\t\t\tduoFreshPending = true;', 'const double opened = nowMs();')
first=section('if (!smReturnPending) {\n            if (settingsView.colorsOpen()', 'be.invalidate();')
retry=section('if (!disp.isOpen() && now >= dispRetryAt)', 'std::lock_guard<std::mutex> l(worker.uiLock);').rstrip()
assert retry.endswith('{')
wake=section('if ((duoFreshPending || smReturnPending) && !disp.isOpen()) {','else if (independent)')
src=r"""
#include <algorithm>
#include <cassert>
#include <string>
struct Display {
    int calls=0, blanks=0, failures=0;
    bool live=false;
    bool isOpen(){return live;}
    bool open(int,std::string&,bool deferred=false){
        assert(!deferred); return live=(++calls>failures);
    }
    void blank(){++blanks;}
    int width(int screen=-1){assert(live);return screen==0?1920:1280;}
    int height(){assert(live);return 960;}
    void setColors(int){assert(live);}
} disp;
struct Input {
    int calls=0;
    void open(int,int w,int h,int top){assert(disp.live && w==1280 && h==960 && top==1920);++calls;}
} input;
struct Settings {bool colorsOpen(){return false;}} settingsView;
struct Sound {int calls=0;void prime(){++calls;}} sound;
struct Backend {void invalidate(){}} be;
struct Options {int top=0,touch=0;} o;
void applyColors(const char*){assert(disp.live);}
int ScreenColors(){return 0;}
void logf(const char*,...){}
void usleep(int){assert(false);}
double now=0;
double nowMs(){return now;}
int main(){
  for(int errors:{0,1,2,100}) {
    now=100;disp={};disp.failures=errors;input={};sound={};
    bool duoUiPacing=false,smGame=true,duoFreshPending=false,keepDuoDisplay=false;
    bool smReturnPending=false,duoMenuAudio=true,quit=false,dirty=false,drawn=true;
    int openTries=0;
    double dispRetryAt=0;
    std::string err;
""" + initial + first + """
    assert(disp.calls==1);
    if(errors)assert(smReturnPending && !input.calls);
    for(int i=0;i<errors;i++){
        int timeout=-1;
""" + wake + """
        assert(timeout==(i==0?50:100));
        now+=timeout-1;
        auto tick=[&](){
""" + retry[:-1] + """
        };
        tick();assert(disp.calls==i+1 && !input.calls);
        ++now;tick();assert(disp.calls==i+2);
        if(i==errors-1)assert(dirty && !drawn && sound.calls==1);
    }
    assert(!smReturnPending && disp.live && !disp.blanks && input.calls==1);
  }
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'test'
    sp.run(['g++','-std=c++17','-x','c++','-','-o',exe],input=src,text=True,check=True)
    sp.run([exe],check=True)
print('PASS mock immediate return and 1/2/100 busy display failures')

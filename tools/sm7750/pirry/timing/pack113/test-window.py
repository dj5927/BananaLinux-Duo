"""Replay the existing SDL2 presentation counter against the candidate pause markers."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

source, main, cc, root=map(Path,sys.argv[1:])
s=source.read_text()
start=s.index('    if(gl) {\n        static Uint64 first, read_sum, rotate_sum, flip_sum;')
end=s.index('    return 0;',start)
main_text=main.read_text()
pause, resume = [line[line.index('fprintf('):].strip() for line in main_text.splitlines()
                 if 'duo-frame-break ' in line]
fixture=r'''
#include <stdio.h>
#include <stdint.h>
typedef uint64_t Uint64;
static Uint64 clock_us=10000;
static Uint64 SDL_GetPerformanceFrequency(void){return 1000000;}
static Uint64 SDL_GetPerformanceCounter(void){return clock_us;}
static void present(Uint64 interval){
    int gl=1;
    Uint64 read_ticks=2000, begin=clock_us+interval-6000, rotated=begin+1000;
    clock_us+=interval;
''' +s[start:end]+'''
}
int main(void){
    for(int i=0;i<121;i++)present(16667);
    '''+pause+'''
    clock_us+=4000000;
    '''+resume+'''
    for(int i=0;i<121;i++)present(16667);
    for(int i=0;i<30;i++)present(200000);
    return 0;
}
'''
summary=runpy.run_path(str(Path(__file__).resolve().parents[1]/'frames.py'))['summary']
with tempfile.TemporaryDirectory() as temp:
    binary=Path(temp)/'sample'
    subprocess.run([cc,'-Wall','-Werror','-O2','-x','c','-','-o',binary],
                   input=fixture.encode(),check=True)
    lines=subprocess.run(['qemu-aarch64','-L',root,binary],capture_output=True,
                         check=True,timeout=8).stderr.splitlines()
    assert len(lines)==7,lines
    assert summary(lines[3])['window_fps']<1
    corrected=summary(b'\n'.join(lines[:5]))
    assert corrected['excluded_menu_windows']==1 and corrected['frames']==240,corrected
    assert 59.9 < corrected['window_fps'] < 60.2,corrected
    slow=summary(b'\n'.join(lines[5:]))
    assert slow['window_fps']==5 and slow['frames']==30,slow
    print('PASS actual SDL counter with deterministic clock',corrected,slow)

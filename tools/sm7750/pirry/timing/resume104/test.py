"""Exercise the actual limiter code with a deterministic microsecond clock."""
from pathlib import Path
import subprocess as sp
import sys
from tempfile import TemporaryDirectory
import resume

path, cxx = sys.argv[1:]
fixture = r'''
#include <cassert>
#include <cstdio>
#include <cstdint>
using s64=int64_t; using u64=uint64_t; using u32=uint32_t;
struct {bool IsPal;u64 tickfreq,OneFrameTime;} yabsys;
int FrameAdvanceVariable,autoframeskipenab,skipnextframe,framestoskip;
int enableFrameLimit,frameLimitShift;
u32 framecount;
s64 onesecondticks,curticks,diffticks,lastticks;
u64 now;
u64 YabauseGetTicks(){return now++;}
void YabNanosleep(u64 us){now+=us;}
'''
tests = r'''
int main(){
  int cases=0, requests=0;
  for(int pal=0;pal<2;++pal) for(int fast=0;fast<2;++fast)
  for(int skip=0;skip<2;++skip) for(int count=1;count<=((pal?50:60)<<fast);++count){
    now=1000000;
    yabsys={bool(pal),1000000,1000000u/(pal?50:60)};
    autoframeskipenab=skip;
    skipnextframe=framestoskip=0;
    VDP2SetFrameLimit(fast?2:0);
    for(int i=0;i<count;++i){
      now+=2000;
      frameSkipAndLimit();
      assert(!skipnextframe);
    }
    now+=3000000;
#if FIXED
    BananaSaturnResumed();
    BananaSaturnResumed();
#endif
    frameSkipAndLimit();
#if FIXED
    requests+=skipnextframe;
    assert(!skipnextframe && !framestoskip && !framecount && !onesecondticks);
    const u64 start=now;
    for(int i=0;i<((pal?50:60)<<fast);++i){
      now+=2000;
      frameSkipAndLimit();
      assert(!skipnextframe);
    }
    assert(now-start>=999000 && now-start<=999010);
    // The stock limiter reanchors on second rollover. Inject load after it.
    now+=2000;
    frameSkipAndLimit();
    assert(!skipnextframe);
    now+=50000;
    frameSkipAndLimit();
    assert(skipnextframe==skip);
#else
    requests+=skipnextframe;
    assert(skipnextframe==int(skip && count<((pal?50:60)<<fast)));
#endif
    ++cases;
  }
  assert(requests==(FIXED?0:326));
  std::printf("fixed=%d cases=%d skips=%d PASS\n",FIXED,cases,requests);
}
'''
with TemporaryDirectory() as tmp:
    for fixed, data in enumerate([Path(path).read_text(),resume.limiter(path)]):
        part = data[data.index('void VDP2SetFrameLimit('):data.index('void vdp2VBlankIN(void) {')]
        source = Path(tmp)/'clock.cpp'
        source.write_text(fixture+part+tests)
        exe = Path(tmp)/'test'
        sp.run([cxx,'-std=c++17','-O2','-static',f'-DFIXED={fixed}',source,'-o',exe],check=True)
        sp.run(['qemu-aarch64','-cpu','cortex-a53',exe],timeout=12,check=True)

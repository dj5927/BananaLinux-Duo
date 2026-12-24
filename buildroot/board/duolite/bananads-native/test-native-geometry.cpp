#include "duolite-native.h"
#include <cassert>
#include <cstdio>
int main() {
    uint32_t ids[]={21,11,31,22,12,32};
    assert(bd_lite::roster(ids,6,{21,11,31,22,12,32}));
    assert(!bd_lite::roster(ids,5,{21,11,31,22,12,32}));
    assert(!bd_lite::roster(ids,6,{21,11,31,22,12,31}));
    ids[5]=99; assert(!bd_lite::roster(ids,6,{21,11,31,22,12,32}));
    assert(bd_lite::touchRole("/devices/4a88000.i2c/input")==0);
    assert(bd_lite::touchRole("/devices/4c80000.i2c/input")==1);
    assert(bd_lite::touchRole("/devices/4a88000.i2c/4c80000.i2c")==-1);
    assert(bd_lite::touchRole("/devices/usb/input")==-1);
    auto r=bd_lite::fit(1080,1920,192,256);
    assert(r.x==0 && r.y==240 && r.w==1080 && r.h==1440);
    r=bd_lite::fit(1280,960,256,192);
    assert(!r.x && !r.y && r.w==1280 && r.h==960);
    int x,y;
    assert(!bd_lite::stylus(0,50,239,x,y));
    assert(!bd_lite::stylus(0,50,1680,x,y));
    assert(bd_lite::stylus(0,0,240,x,y)&&x==255&&y==0);
    assert(bd_lite::stylus(0,1079,1679,x,y)&&x==0&&y==191);
    assert(bd_lite::stylus(1,1279,959,x,y)&&x==255&&y==191);
    assert(!bd_lite::stylus(-1,10,20,x,y));
    uint32_t src[]={1,2,3,4,5,6}; // 3x2
    uint32_t dst[12]; std::fill(std::begin(dst),std::end(dst),0xdeadbeefu);
    assert(bd_lite::rotate270(reinterpret_cast<uint8_t*>(dst),16,sizeof dst,src,3,2));
    assert(dst[0]==3&&dst[1]==6&&dst[4]==2&&dst[5]==5&&dst[8]==1&&dst[9]==4);
    for(int i=0;i<3;i++) assert(dst[4*i+2]==0xdeadbeefu&&dst[4*i+3]==0xdeadbeefu);
    assert(!bd_lite::rotate270(reinterpret_cast<uint8_t*>(dst),4,sizeof dst,src,3,2));
    assert(!bd_lite::rotate270(reinterpret_cast<uint8_t*>(dst),16,32,src,3,2));
    puts("PASS native exact roster, asymmetric rotated padded scanout, touch roles/4:3 bars");
}

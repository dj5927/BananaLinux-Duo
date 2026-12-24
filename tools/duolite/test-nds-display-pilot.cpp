// SPDX-License-Identifier: GPL-2.0-or-later
#include "nds-display-pilot.h"
#include <cassert>
#include <cstdio>
#include <vector>
int main() {
    using namespace nds_lite;
    assert(exact(top,bottom) && !exact(bottom,top));
    assert(!exact({"DSI-2",{1080,1920,270},"4a88000.i2c"},bottom));
    assert(leaseInventory({1,2,3,4,5,6},true,2,2,2));
    assert(!leaseInventory({1,2,3,4,5,5},true,2,2,2));
    assert(!leaseInventory({1,2,3,4,5,6},false,2,2,2));
    assert(!leaseInventory({1,2,3,4,5,6},true,1,1,1));
    auto a=stylus("/sys/4c80000.i2c/input",1279,959,false);
    assert(a.valid && a.x==255 && a.y==191);
    assert(!stylus("/sys/4a88000.i2c/input",0,0,false).valid);
    assert(!stylus("/sys/4c80000.i2c/input",0,0,true).valid);
    assert(!stylus("/sys/usb",0,0,false).valid);
    assert(!stylus("/sys/4a88000.i2c/4c80000.i2c",0,0,true).valid);
    assert(!stylus("/sys/4a88000.i2c/input",0,1919,true).valid); // top bezel
    a=stylus("/sys/4a88000.i2c/input",0,1679,true);
    assert(a.valid && a.x==0 && a.y==0); // logical top-left of DS viewport
    a=stylus("/sys/4a88000.i2c/input",1079,240,true);
    assert(a.valid && a.x==255 && a.y==191);
    std::vector<uint32_t> ds(256*192);
    for(int y=0;y<192;y++) for(int x=0;x<256;x++) ds[y*256+x]=0xff000000u|(y<<8)|x;
    for(auto out:{top,bottom}){
        int w=out.geometry.physicalW,h=out.geometry.physicalH;
        size_t stride=w+13;
        std::vector<uint32_t> fb(stride*h,0xdeadbeef);
        assert(!present(out,(uint8_t*)fb.data(),(w-1)*4,ds.data()));
        assert(present(out,(uint8_t*)fb.data(),stride*4,ds.data()));
        for(int y=0;y<h;y++) for(size_t x=w;x<stride;x++) assert(fb[y*stride+x]==0xdeadbeef);
        if(out.connector=="DSI-1"){
            assert(fb[0]==0 && fb[1919*stride]==0);
            assert(fb[1679*stride]==ds[0]);
            assert(fb[240*stride+1079]==ds.back());
        } else {
            assert(fb[0]==ds[0] && fb[959*stride+1279]==ds.back());
        }
    }
    std::puts("PASS NDS dual-panel candidate geometry, pitch, exact touch inverse and typed inventory guard");
}

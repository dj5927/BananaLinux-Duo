// SPDX-License-Identifier: GPL-3.0-or-later
#include "duolite-native.h"
#include <cassert>
#include <chrono>
#include <cstdio>
#include <vector>
using namespace bd_lite;
int main(){
    const uint32_t src[]={0x110000,0x002200,0x000033,0xabcdef};
    // Rotated source corners, letterbox and padded rows stay untouched.
    std::vector<uint32_t> top(6*6,0);for(int y=0;y<6;++y)top[y*6+4]=top[y*6+5]=0xdeadbeef;
    Rect old{};
    assert(nativeBlit((uint8_t*)top.data(),24,top.size()*4,4,6,src,2,2,true,old));
    assert(top[0]==0&&top[30]==0&&top[24]==0x110000&&top[6]==0x002200&&top[27]==0x000033&&top[9]==0xabcdef);
    for(int y=0;y<6;++y)assert(top[y*6+4]==0xdeadbeef&&top[y*6+5]==0xdeadbeef);
    std::vector<uint32_t> bottom(4*4);Rect oldb{};
    assert(nativeBlit((uint8_t*)bottom.data(),16,bottom.size()*4,4,4,src,2,2,false,oldb));
    assert(bottom[0]==src[0]&&bottom[3]==src[1]&&bottom[12]==src[2]&&bottom[15]==src[3]);
    // A changed viewport clears previously lit pixels, but not stride padding.
    assert(nativeBlit((uint8_t*)top.data(),24,top.size()*4,4,6,src,4,1,true,old));
    assert(top[0]==0&&top[3]==0&&top[4]==0xdeadbeef);
    assert(!nativeBlit((uint8_t*)top.data(),8,top.size()*4,4,6,src,2,2,true,old));
    assert(!nativeBlit((uint8_t*)top.data(),24,10,4,6,src,2,2,true,old));
    FlipPair ack;
    assert(!ack.begin(0,3)&&!ack.begin(1,1));assert(ack.begin(1,3));
    assert(ack.accept(2,1)==-1&&ack.mask==3&&ack.seen==0);
    assert(ack.accept(1,1)==0&&ack.mask==3&&ack.seen==1);
    assert(ack.accept(1,1)==-1&&ack.mask==3&&ack.seen==1);
    assert(ack.accept(1,4)==-1&&ack.mask==3);
    assert(ack.accept(1,2)==1&&ack.mask==0);
    assert(ack.accept(1,1)==-1);assert(ack.begin(2,3));
    assert(ack.accept(1,2)==-1&&ack.accept(2,2)==0&&ack.accept(2,1)==1);
    std::vector<uint32_t> p(512*384,0x123456),a(1080*1920),b(1280*960);Rect x{},y{};
    auto begin=std::chrono::steady_clock::now();
    for(int i=0;i<120;++i){p[i]=i;assert(nativeBlit((uint8_t*)a.data(),1080*4,a.size()*4,1080,1920,p.data(),512,384,true,x));assert(nativeBlit((uint8_t*)b.data(),1280*4,b.size()*4,1280,960,p.data(),512,384,false,y));}
    auto us=std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-begin).count();
    assert(x.x==0&&x.y==240&&x.w==1080&&x.h==1440&&y.x==0&&y.y==0&&y.w==1280&&y.h==960);
    std::printf("PASS native geometry, stride/bar ownership, paired exact ACK; host cached synthetic two-panel conversion %.3f ms/frame, not handheld timing\n",us/120000.0);
}

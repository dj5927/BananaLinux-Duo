#include "banana-blank-vmu.h"
#include <array>
#include <cassert>
#include <cstdio>
#include <algorithm>
static unsigned get(const uint8_t* p){return p[0]+256u*p[1];}
int main(){
    std::array<uint8_t,131072> data;data.fill(0xff);
    assert(!flycast_banana::blank_vmu(data.data(),data.size()-1));
    assert(flycast_banana::blank_vmu(data.data(),data.size()));
    auto* root=data.data()+255*512;
    auto* fat=data.data()+254*512;
    assert(std::all_of(root,root+16,[](uint8_t x){return x==0x55;}));
    assert(get(root+0x40)==255&&get(root+0x44)==255&&get(root+0x46)==254);
    assert(get(root+0x48)==1&&get(root+0x4a)==253&&get(root+0x4c)==13);
    assert(get(root+0x50)==200&&get(root+0x52)==31&&get(root+0x56)==128);
    for(unsigned i=0;i<200;++i)assert(get(fat+2*i)==0xfffc);
    unsigned b=253,count=0;while(b!=0xfffa){assert(b>=241&&b<=253&&count++<13);b=get(fat+2*b);}
    assert(count==13&&get(fat+2*254)==0xfffa&&get(fat+2*255)==0xfffa);
    // Empty user + hidden + directory regions, including previously unused
    // FAT allocations and stale file data, not merely cleared directory entries.
    assert(std::all_of(data.begin(),data.begin()+254*512,[](uint8_t x){return x==0;}));
    puts("PASS blank VMU: 128KiB, 200 free user blocks, FAT/root/13 empty dirs, no payload");
}

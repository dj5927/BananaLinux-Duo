// SPDX-License-Identifier: GPL-2.0-or-later
// Fresh VMU filesystem; derived from the documented disk layout, never from
// a real card dump. https://kos-docs.dreamcast.wiki/vmufs_8h_source.html
// https://www.elysianshadows.com/vmu/filesystem.html
#pragma once
#include <cstdint>
#include <cstddef>
#include <cstring>
namespace flycast_banana {
inline void le16(uint8_t* p,uint16_t v){p[0]=uint8_t(v);p[1]=uint8_t(v>>8);}
inline bool blank_vmu(uint8_t* p,size_t size){
    constexpr unsigned block=512;
    if(!p||size!=256*block)return false;
    std::memset(p,0,size);
    auto* root=p+255*block;
    auto* fat=p+254*block;
    std::memset(root,0x55,16);
    // Fixed valid BCD date, not copied from an old card: 2000-01-01 Saturday.
    root[0x30]=0x20;root[0x32]=0x01;root[0x33]=0x01;root[0x37]=5;
    le16(root+0x40,255);le16(root+0x42,0);le16(root+0x44,255);
    le16(root+0x46,254);le16(root+0x48,1);
    le16(root+0x4a,253);le16(root+0x4c,13);
    le16(root+0x50,200);le16(root+0x52,31);
    le16(root+0x54,0);le16(root+0x56,128);
    for(unsigned i=0;i<=240;++i)le16(fat+2*i,0xfffc);
    // System directory chain, highest block first; FAT and root end here.
    le16(fat+2*241,0xfffa);
    for(unsigned i=242;i<=253;++i)le16(fat+2*i,uint16_t(i-1));
    le16(fat+2*254,0xfffa);le16(fat+2*255,0xfffa);
    return true;
}
}

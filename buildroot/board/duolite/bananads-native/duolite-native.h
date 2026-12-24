// SPDX-License-Identifier: GPL-3.0-or-later
// Only included by the Lite-specific native patch. Preserve RG DS stock source.
#pragma once
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstring>
#include <string_view>
#include <vector>
namespace bd_lite {
inline bool roster(const uint32_t* objects, size_t count, const std::array<uint32_t,6>& expected) {
    if (!objects || count!=expected.size()) return false;
    for (auto id: expected) {
        if (!id || std::count(expected.begin(),expected.end(),id)!=1 ||
            std::count(objects,objects+count,id)!=1) return false;
    }
    return true;
}
inline int touchRole(std::string_view path) {
    bool top=path.find("4a88000.i2c")!=path.npos, bottom=path.find("4c80000.i2c")!=path.npos;
    return top==bottom ? -1 : top?0:1;
}
struct Rect { int x,y,w,h; };
inline Rect fit(int w,int h,int sw,int sh) {
    if (w<=0||h<=0||sw<=0||sh<=0) return {};
    int fw=w,fh=int(int64_t(w)*sh/sw);
    if(fh>h){ fh=h;fw=int(int64_t(h)*sw/sh); }
    return {(w-fw)/2,(h-fh)/2,fw,fh};
}
// Native top is 1080x1920 (rotation 270). A 4:3 source occupies a
// centered 1080x1440 native rectangle. Lower is 1280x960 unrotated.
inline bool stylus(int role,int x,int y,int& tx,int& ty) {
    if(role!=0&&role!=1) return false;
    int w=role==0?1080:1280,h=role==0?1920:960;
    if(x<0||y<0||x>=w||y>=h) return false;
    auto r=fit(w,h,role==0?192:256,role==0?256:192);
    if(x<r.x||y<r.y||x>=r.x+r.w||y>=r.y+r.h) return false;
    if(role==0){tx=(r.h-1-(y-r.y))*256/r.h;ty=(x-r.x)*192/r.w;}
    else {tx=(x-r.x)*256/r.w;ty=(y-r.y)*192/r.h;}
    return true;
}
// Read cached logical rows; write contiguous native rows, never padding.
inline bool rotate270(uint8_t* dst,size_t pitch,size_t bytes,const uint32_t* src,int sw,int sh) {
    if(!dst||!src||sw<=0||sh<=0||pitch<size_t(sh)*4||pitch%4||bytes/pitch<size_t(sw)) return false;
    static thread_local std::vector<uint32_t> row; row.resize(sh);
    for (int y=0;y<sw;++y) {
        for(int x=0;x<sh;++x) row[x]=src[size_t(x)*sw+sw-1-y];
        std::memcpy(dst+size_t(y)*pitch,row.data(),size_t(sh)*4);
    }
    return true;
}
}

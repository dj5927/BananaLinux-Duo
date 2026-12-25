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

// An MSM SM6125 has one scaler for two LCDs. Convert cached logical frames
// into native-size XRGB8888 scanout before any atomic request; no scaler
// resource is consumed. The bars only need clearing after a viewport change.
inline bool nativeBlit(uint8_t* dst,size_t pitch,size_t bytes,int dw,int dh,
        const uint32_t* src,int sw,int sh,bool top,Rect& previous) {
    if(!dst||!src||dw<=0||dh<=0||sw<=0||sh<=0||dw>2048||dh>2048||sw>2048||sh>2048||
        pitch<size_t(dw)*4||pitch%4||bytes/pitch<size_t(dh))return false;
    int rw=top?sh:sw,rh=top?sw:sh;
    Rect view=fit(dw,dh,rw,rh);
    if(view.w<=0||view.h<=0)return false;
    if(previous.w && (previous.x!=view.x||previous.y!=view.y||previous.w!=view.w||previous.h!=view.h)) {
        for(int y=0;y<dh;++y)std::memset(dst+size_t(y)*pitch,0,size_t(dw)*4);
    }
    previous=view;
    // Transpose in cache-sized tiles before scaling the rotated top. The
    // target is write-combine memory; every destination row is contiguous.
    static thread_local std::vector<uint32_t> rot,row;
    static thread_local std::vector<int> xm;
    if(top) {
        rot.resize(size_t(sw)*sh);
        for(int y=0;y<sh;y+=16)for(int x=0;x<sw;x+=16)
            for(int sy=y;sy<std::min(y+16,sh);++sy)
                for(int sx=x;sx<std::min(x+16,sw);++sx)
                    rot[size_t(sw-1-sx)*sh+sy]=src[size_t(sy)*sw+sx];
        src=rot.data();
    }
    row.resize(view.w);xm.resize(view.w);
    for(int x=0;x<view.w;++x)xm[x]=int(int64_t(x)*rw/view.w);
    int last=-1;
    for(int y=0;y<view.h;++y) {
        int sy=int(int64_t(y)*rh/view.h);
        if(sy!=last) {
            const uint32_t* in=src+size_t(sy)*rw;
            if(rw==view.w)for(int x=0;x<view.w;++x)row[x]=in[x]&0xffffff;
            else for(int x=0;x<view.w;++x)row[x]=in[xm[x]]&0xffffff;
            last=sy;
        }
        std::memcpy(dst+size_t(y+view.y)*pitch+size_t(view.x)*4,row.data(),size_t(view.w)*4);
    }
    return true;
}
// The only nonblocking scanout is one pair with one unique serial. Reject
// duplicates, foreign CRTC, missing/stale serial before promoting either.
struct FlipPair {
    uintptr_t token=0;unsigned mask=0,seen=0;
    bool begin(uintptr_t serial,unsigned requested) {
        if(mask||!serial||requested!=3)return false;
        token=serial;mask=requested;seen=0;return true;
    }
    int accept(uintptr_t serial,unsigned bit) {
        if(!mask||serial!=token||(bit!=1&&bit!=2)||!(mask&bit)||(seen&bit))return -1;
        seen|=bit;
        if(seen!=mask)return 0;
        mask=seen=0;return 1;
    }
};
}

// SPDX-License-Identifier: MIT
#pragma once
// Parent-only state for the pinned private Qt/Weston diagnostic.
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wmissing-field-initializers"
#include "qt-diagnostic-wire.h" // exact worker be007d9b wire, byte-identical
#pragma GCC diagnostic pop
#include <array>
#include <cstdint>
#include <vector>
#include <cmath>
namespace banana::qt_parent {
using Control=std::array<uint8_t,BQ_CONTROL_BYTES>;
using Frame=std::array<uint8_t,BQ_FRAME_BYTES>;
enum class Received { invalid, session, pixels, discarded, stopped };
class Wire {
    bq_geometry geo{};
    std::array<uint8_t,16> gen{};
    uint64_t inputSeq=0,frameSeq=0,captureSeq=0,displaySeq=0;
    bool ready_=false,capturing=false,frameTaken=false,stopping=false,stopped_=false;
public:
    bool init(uint32_t w,uint32_t h,const std::array<uint8_t,16>& generation) {
        if(!bq_geometry_init(&geo,w,h))return false;
        bool any=false;for(auto x:generation)any|=x!=0;
        if(!any)return false;
        gen=generation;return true;
    }
    const bq_geometry& geometry() const { return geo; }
    bool ready() const { return ready_; }
    bool stopped() const { return stopped_; }
    bool waiting() const { return capturing||frameTaken||displaySeq; }
    bool capture(Control& out) {
        if(!ready_||stopping||waiting()||frameSeq==UINT64_MAX)return false;
        captureSeq=++frameSeq;capturing=true;
        bq_ctl_encode(out.data(),gen.data(),BQ_CAPTURE,captureSeq,0,0);return true;
    }
    bool input(uint8_t kind,uint32_t a,uint32_t b,Control& out) {
        if(!ready_||stopping||inputSeq==UINT64_MAX)return false;
        if(kind==BQ_KEY) { if(a<BQ_KEY_UP||a>BQ_KEY_BACKTAB||b>1)return false; }
        else if(kind==BQ_POINT) { if(a>=geo.width||b>=geo.height)return false; }
        else if(kind==BQ_BUTTON) { if(a!=BQ_BUTTON_LEFT||b>1)return false; }
        else return false;
        bq_ctl_encode(out.data(),gen.data(),kind,++inputSeq,a,b);return true;
    }
    bool stop(Control& input,Control& peer) {
        if(stopping||inputSeq==UINT64_MAX||frameSeq==UINT64_MAX)return false;
        stopping=true;
        bq_ctl_encode(input.data(),gen.data(),BQ_STOP,++inputSeq,0,0);
        bq_ctl_encode(peer.data(),gen.data(),BQ_STOP,++frameSeq,0,0);return true;
    }
    Received receive(const Frame& raw) {
        const auto* p=raw.data();
        if(memcmp(p,"BQF1",4)||p[4]!=1||p[6]||p[7]||memcmp(p+8,gen.data(),16))return Received::invalid;
        auto seq=bq_get64(p+24),bytes=bq_get64(p+48);
        bool validGeometry=bq_get32(p+32)==geo.width&&bq_get32(p+36)==geo.height&&
            bq_get32(p+40)==geo.stride&&bq_get32(p+44)==BQ_XRGB8888;
        if(p[5]==BQ_SESSION_READY) {
            if(ready_||seq||bytes||!validGeometry)return Received::invalid;
            ready_=true;return stopping?Received::discarded:Received::session;
        }
        if(p[5]==BQ_FRAME_READY) {
            if(!ready_||!capturing||seq!=captureSeq||!validGeometry||bytes!=geo.bytes)return Received::invalid;
            capturing=false;
            if(stopping)return Received::discarded;
            frameTaken=true;return Received::pixels;
        }
        if(p[5]==BQ_STOPPED) {
            if(!stopping||stopped_||seq!=frameSeq||bytes||bq_get32(p+32)||bq_get32(p+36)||
                bq_get32(p+40)||bq_get32(p+44))return Received::invalid;
            stopped_=true;capturing=false;return Received::stopped;
        }
        return Received::invalid;
    }
    uint64_t frameId() const { return frameTaken?captureSeq:0; }
    bool discardStartup() {if(!frameTaken||stopping)return false;frameTaken=false;return true;}
    bool submitted(uint64_t id) {
        if(!frameTaken||id!=captureSeq||displaySeq||stopping)return false;
        frameTaken=false;displaySeq=id;return true;
    }
    bool completed(uint64_t id) {
        if(!displaySeq||id!=displaySeq)return false;
        displaySeq=0;return true;
    }
};
enum class Sample { invalid, initial, toggled };
inline Sample sample(const std::vector<uint32_t>& pixels,const bq_geometry& g) {
    if(g.width<24||g.height<24||pixels.size()!=g.bytes/4u)return Sample::invalid;
    const auto at=[&](unsigned x,unsigned y){return pixels[size_t(y)*g.width+x]&0xffffffu;};
    if(at(g.width/8,g.height/6)!=0x183860||at(g.width/8,g.height/2)!=0xd8283c||
       at(g.width/8,5*g.height/6)!=0x23aa5a)return Sample::invalid;
    // Three center-block pixels: one virtual cursor must not mask the result.
    unsigned dark=0,yellow=0;
    for(unsigned x:{5*g.width/12,g.width/2,7*g.width/12}) {
        uint32_t p=at(x,g.height/2);dark+=p==0x2a2a2a;yellow+=p==0xf5dc41;
    }
    return dark>=2?Sample::initial:yellow>=2?Sample::toggled:Sample::invalid;
}
inline bool point(float x,float y,const bq_geometry& g,uint32_t& a,uint32_t& b) {
    if(!std::isfinite(x)||!std::isfinite(y)||x<0||y<0||x>=g.width||y>=g.height)return false;
    a=static_cast<uint32_t>(x);b=static_cast<uint32_t>(y);return true;
}
} // namespace banana::qt_parent

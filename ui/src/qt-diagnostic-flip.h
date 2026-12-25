// SPDX-License-Identifier: MIT
#pragma once
#include <cstdint>
namespace banana {
// One actual top flip at a time, with independent monotonic ticket and exact
// CRTC. No unknown or duplicate event can acknowledge a diagnostic frame.
class QtDiagnosticFlip {
    uintptr_t counter=0,token=0;uint64_t seq=0,ack=0;uint32_t crtc=0;
public:
    bool idle() const{return !token&&!ack;}
    uintptr_t prepare(uint64_t id,uint32_t owner) {
        if(!idle()||!id||!owner||counter>=(UINTPTR_MAX>>3)-1)return 0;
        token=(++counter<<3)|6u;seq=id;crtc=owner;return token;
    }
    void rejected(uintptr_t t){if(token==t){token=0;seq=0;crtc=0;}}
    bool complete(uintptr_t t,uint32_t c) {
        if(!token||t!=token||c!=crtc||!c)return false;
        ack=seq;token=0;seq=0;crtc=0;return true;
    }
    uint64_t take(){auto value=ack;ack=0;return value;}
    void reset(){token=0;seq=0;ack=0;crtc=0;} // retain counter across sessions
};
}

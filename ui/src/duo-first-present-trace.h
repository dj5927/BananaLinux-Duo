#pragma once
#include <array>
#include <cstdint>

namespace banana {
// A bounded, passive one-shot receipt for fresh post-resume/return pixels.
// A DRM page-flip event acknowledges scanout, not photon/backlight latency.
// A synchronous modeset is reported separately and never called an event.
class DuoFirstPresentTrace {
public:
    enum class Kind { off, resume, gameReturn };
    struct Receipt {
        Kind kind=Kind::off;
        unsigned lane=0;
        uint64_t originUs=0, submitUs=0, dispatchUs=0, drmUs=0;
        bool drmMonotonic=false, event=false;
    };
    bool active() const { return kind_!=Kind::off; }
    void reset() { kind_=Kind::off; lanes_={}; }
    void arm(Kind kind,uint64_t origin,uint64_t now,bool monotonic) {
        reset();
        if (kind==Kind::off || !origin || origin>now) return;
        kind_=kind; origin_=origin; armed_=now; monotonic_=monotonic;
    }
    void submitted(unsigned lane,uint64_t cookie,uint64_t now) {
        if (!valid(lane,now) || !cookie || lanes_[lane].submit) return;
        lanes_[lane].cookie=cookie; lanes_[lane].submit=now;
    }
    bool acknowledged(unsigned lane,uint64_t cookie,uint64_t drm,uint64_t now,Receipt& out) {
        if (!valid(lane,now) || !cookie) return false;
        auto& state=lanes_[lane];
        if (!state.submit || state.cookie!=cookie || now<state.submit) return false;
        // Compare only a proven CLOCK_MONOTONIC DRM timestamp in range.
        const bool trustworthy=monotonic_ && drm>=origin_ && drm<=now;
        out={kind_,lane,origin_,state.submit,now,drm,trustworthy,true};
        finish(lane); return true;
    }
    bool modesetAccepted(unsigned lane,uint64_t now,Receipt& out) {
        if (!valid(lane,now) || lanes_[lane].submit) return false;
        out={kind_,lane,origin_,now,now,0,false,false};
        finish(lane); return true;
    }
private:
    struct Lane { uint64_t cookie=0,submit=0; bool done=false; };
    bool valid(unsigned lane,uint64_t now) {
        if (!active() || lane>=2 || now<armed_) return false;
        if (now-armed_>5000000) { reset(); return false; }
        return !lanes_[lane].done;
    }
    void finish(unsigned lane) {
        lanes_[lane].done=true;
        if (lanes_[0].done && lanes_[1].done) reset();
    }
    Kind kind_=Kind::off;
    uint64_t origin_=0,armed_=0;
    bool monotonic_=false;
    std::array<Lane,2> lanes_{};
};
}

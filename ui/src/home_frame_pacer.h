#pragma once
#include <algorithm>
#include <cmath>

// Outer Home/Library event-loop pacing, independent of KMS buffer ownership.
// Only the verified Lite independent path uses this; paired views retain the
// existing 60 Hz idle guard. Time is monotonic milliseconds supplied by caller.
class HomeFramePacer {
public:
    enum class Outcome { idle, queued, waiting, retry, drain };
    void reset() {
        waiting_=false; mask_=0; retryCount_=0; retryAt_=idleAt_=0;
    }
    void observe(unsigned mask) {
        if (mask!=mask_) {
            if (trace_.active) ++trace_.events;
            waiting_=false; retryCount_=0; retryAt_=0; idleAt_=0;
        }
        mask_=mask;
    }
    bool readyDeferred(bool ready, bool dirty, double now) const {
        // A CRTC becoming free makes its staged pixels immediately useful.
        // A new explicit input/view invalidation still deserves fresh pixels.
        return ready && !dirty && now>=retryAt_;
    }
    bool canCompose(bool dirty, bool ready, double now) const {
        if (now<retryAt_) return false;
        if (dirty) return true;
        if (ready || waiting_) return false;
        return now>=idleAt_;
    }
    bool canPresent(double now) const { return now>=retryAt_; }
    void presented(Outcome outcome, double now, unsigned mask) {
        mask_=mask;
        waiting_=false;
        if (trace_.active) {
            ++trace_.attempts;
            switch(outcome) {
                case Outcome::idle: ++trace_.idle; break;
                case Outcome::queued: ++trace_.queued; break;
                case Outcome::waiting: ++trace_.waiting; break;
                case Outcome::retry: ++trace_.retry; break;
                case Outcome::drain: ++trace_.drain; break;
            }
        }
        if (outcome==Outcome::retry) {
            // Busy without a free submission: bounded exponential retry,
            // never a spin. A real completion/new queued flip resets it.
            retryCount_=std::min(4u,retryCount_+1);
            retryAt_=now+double(1u<<retryCount_);
            idleAt_=0;
        } else {
            retryCount_=0; retryAt_=0; idleAt_=0;
            if (outcome==Outcome::waiting) waiting_=mask!=0;
            else if (outcome==Outcome::idle || outcome==Outcome::drain)
                idleAt_=now+1000./60.;
        }
    }
    // -1 means await a DRM/input/worker event, not a speculative redraw.
    int timeout(bool dirty, bool ready, double now) const {
        if (now<retryAt_) return std::max(1,int(std::ceil(retryAt_-now)));
        if (dirty || ready) return 1;
        if (waiting_) return -1;
        return std::max(1,int(std::ceil(idleAt_-now)));
    }
    struct Trace {
        bool active=false;
        unsigned attempts=0, composed=0, deferred=0, queued=0, waiting=0,
                 retry=0, idle=0, drain=0, events=0;
        double from=0, until=0;
    };
    // Eight short interaction windows per session, at most one every 2 s.
    // No per-frame logging and no unbounded trace allocation.
    bool armTrace(double now) {
        if (trace_.active || traceWindows_>=8 || now<nextTraceAt_) return false;
        trace_={}; trace_.active=true; trace_.from=now; trace_.until=now+1500;
        nextTraceAt_=now+2000; ++traceWindows_;
        return true;
    }
    void composed() { if(trace_.active) ++trace_.composed; }
    void deferred() { if(trace_.active) ++trace_.deferred; }
    int traceTimeout(double now) const {
        return trace_.active ? std::max(1,int(std::ceil(trace_.until-now))) : -1;
    }
    bool finishTrace(double now, Trace& out) {
        if(!trace_.active || now<trace_.until) return false;
        out=trace_; trace_.active=false; return true;
    }
private:
    bool waiting_=false;
    unsigned mask_=0, retryCount_=0, traceWindows_=0;
    double retryAt_=0, idleAt_=0, nextTraceAt_=0;
    Trace trace_{};
};

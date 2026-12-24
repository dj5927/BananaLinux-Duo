#pragma once
#include <array>
#include <cerrno>
#include <cstdint>
#include <limits>

// Experimental Home/Library-only scheduler. The caller is the single
// render/event thread; paint must source the newest stable composed canvas.
template<class Damage> class HomeFlipScheduler {
public:
    enum class Mode { coupled, independent, draining };
    enum class Result { idle, queued, busy, requiresDrain };
    struct Plan { unsigned panel, back; uint64_t ticket; Damage damage; };

    explicit HomeFlipScheduler(bool optIn): mode_(optIn ? Mode::independent : Mode::coupled) {}
    Mode mode() const { return mode_; }
    unsigned front(unsigned panel) const { return p_[panel].front; }
    bool pending(unsigned panel) const { return p_[panel].ticket!=0; }
    bool anyPending() const { return pending(0)||pending(1); }
    bool deferred(unsigned panel) const { return p_[panel].dirty; }

    // Call once per render, even if all eligible CRTCs are busy. Do not
    // preserve earlier pixel pointers: the rectangle unions describe what
    // must be copied out of the latest canvas, not out of an older frame.
    void stage(unsigned panel, const Damage& d) {
        if (d.empty()) return;
        auto& p=p_[panel];
        p.missed[0].add(d); p.missed[1].add(d);
        p.dirty=true;
    }

    // submit returns 0 or a positive errno. The caller dispatches events
    // only after submit returns. Only legacy single-target PAGE_FLIP_EVENT,
    // no ASYNC, ALLOW_MODESET, full master take or retry modeset from here.
    template<class Paint, class Submit>
    Result present(Paint&& paint, Submit&& submit, unsigned first=0) {
        if (mode_==Mode::draining) return Result::requiresDrain;
        if (mode_==Mode::coupled && anyPending()) return Result::busy;
        bool queued=false, busy=false;
        for (unsigned i=0;i!=2;++i) {
            const unsigned s=(first+i)&1u;
            auto& p=p_[s];
            if (!p.dirty) continue;
            if (p.ticket) { busy=true; continue; }
            if (serial_ >= (std::numeric_limits<uint64_t>::max() >> 2)) {
                mode_=Mode::draining; return Result::requiresDrain;
            }
            const unsigned back=p.front^1;
            const uint64_t ticket=(++serial_<<2)|(s+1);
            Plan plan{s,back,ticket,p.missed[back]};
            paint(plan);  // queued and actual front buffers never writable here
            const int err=submit(plan);
            if (err==0) {
                p.ticket=ticket; p.queued=back;
                p.missed[back]=Damage{};
                p.dirty=false;
                queued=true;
            } else if (err==EBUSY || err==EAGAIN) {
                busy=true;  // don't lose damage and don't present either stale buffer
            } else {
                mode_=Mode::draining;
                return Result::requiresDrain;
            }
        }
        return queued?Result::queued:busy?Result::busy:Result::idle;
    }

    // Validate both directions: a stale, duplicate, or cross-CRTC cookie
    // must not advance ownership. An event is not proof until dequeued.
    bool completed(unsigned s, uint64_t cookie) {
        if (s>=2 || !cookie || p_[s].ticket!=cookie) return false;
        auto& p=p_[s];
        p.front=p.queued; p.ticket=0;
        return true;
    }

    void beginHandoff() { mode_=Mode::draining; }
    // Only after all cookies drained. The owner still has to give up the
    // display or do its existing blocking reset/modeset, then pass actual
    // observed framebuffer/front indices to resetAfterModeset().
    bool drained() const { return mode_==Mode::draining && !anyPending(); }

    bool resetAfterModeset(bool optIn, const std::array<unsigned,2>& newFront,
                           const std::array<Damage,2>& fullDamage, bool oldFdClosed=false) {
        if ((anyPending()&&!oldFdClosed)||newFront[0]>1||newFront[1]>1) return false;
        for (unsigned s=0;s!=2;++s) {
            p_[s]=Panel{};
            p_[s].front=newFront[s]; stage(s,fullDamage[s]);
        }
        // Even when a real FD was closed, never recycle a ticket in this object.
        mode_=optIn?Mode::independent:Mode::coupled;
        return true;
    }
private:
    struct Panel { unsigned front=0,queued=0; uint64_t ticket=0; bool dirty=false; Damage missed[2]; };
    std::array<Panel,2> p_{};
    uint64_t serial_=0;
    Mode mode_;
};

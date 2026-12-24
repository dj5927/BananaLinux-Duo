#include "duo-first-present-trace.h"
#include <cassert>
#include <cstdio>
using T=banana::DuoFirstPresentTrace;
int main() {
    T t; T::Receipt r;
    // Pre-resume/stale cookies never stand in for the new frame.
    t.arm(T::Kind::resume,1000000,1000000,true);
    assert(!t.acknowledged(0,1,1002000,1002100,r));
    t.submitted(0,2,1003000);
    t.submitted(1,3,1004000);
    assert(!t.acknowledged(0,1,1005000,1005100,r));
    assert(!t.acknowledged(1,2,1005000,1005100,r));
    assert(t.acknowledged(0,2,1016667,1017000,r));
    assert(r.kind==T::Kind::resume && r.lane==0 && r.event && r.drmMonotonic && r.drmUs==1016667 && r.originUs==1000000);
    assert(!t.acknowledged(0,2,1016667,1018000,r));
    assert(t.acknowledged(1,3,1018000,1019000,r) && r.lane==1);
    assert(!t.active());
    // No monotonic capability: event remains real but cross-clock math unknown.
    t.arm(T::Kind::gameReturn,2000000,2005000,false);
    t.submitted(0,4,2006000);
    assert(t.acknowledged(0,4,123,2010000,r) && r.event && !r.drmMonotonic);
    // Fresh modeset only: no claim of DRM-event or actual photons.
    assert(t.modesetAccepted(1,2011000,r) && !r.event && !r.drmMonotonic && r.drmUs==0);
    assert(!t.active());
    // Expired arm, backward time, invalid lane/cookie, duplicated submit.
    t.arm(T::Kind::resume,3000000,3000000,true);
    t.submitted(0,5,3001000); t.submitted(0,6,3002000);
    assert(!t.acknowledged(0,6,3005000,3006000,r));
    assert(!t.acknowledged(2,5,3005000,3006000,r));
    assert(!t.acknowledged(0,5,3005000,2999999,r));
    assert(!t.modesetAccepted(0,3006000,r)); // in-flight event cannot be replaced
    assert(!t.acknowledged(0,5,9000000,9000000,r) && !t.active());
    t.arm(T::Kind::resume,4000000,3999999,true); assert(!t.active());
    t.arm(T::Kind::resume,4000000,4000000,true); t.submitted(0,7,4001000);
    assert(t.acknowledged(0,7,9999999,4002000,r) && !r.drmMonotonic);
    t.reset(); assert(!t.active());
    puts("PASS bounded exact new-flip first-present receipt; event vs ioctl, per-panel, stale/duplicate/wrong cookie, monotonic capability and clock bounds");
}

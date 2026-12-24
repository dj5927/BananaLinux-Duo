#include "kms.h"
#include "home_frame_pacer.h"
#include <cassert>
#include <cstdio>
#include <vector>
using S=HomeFlipScheduler<banana::Damage>;
using O=HomeFramePacer::Outcome;

struct Run { unsigned flips=0, loops=0; double maxGap=0; };
// Simulates the *outer* event loop, not just two ownership lanes.
// Native lower panel is static/free. Upper animation takes 8 ms; a DRM
// callback can arrive during composition but isn't consumed until poll.
static Run simulate(bool fixed) {
    HomeFramePacer pacer;
    S scheduler(true);
    constexpr double refresh=16.667;
    double now=0, quiet=0, due=-1, last=-1;
    uint64_t ticket=0;
    Run run;
    while(now<500 && ++run.loops<10000) {
        const unsigned mask=unsigned(scheduler.pending(0));
        pacer.observe(mask);
        bool ready=scheduler.deferred(0)&&!scheduler.pending(0);
        const bool compose=fixed?pacer.canCompose(false,ready,now):now>=quiet;
        bool drawn=false;
        if(compose) {
            now+=8;
            scheduler.stage(0,{0,0,5,1});
            drawn=true;
        }
        ready=scheduler.deferred(0)&&!scheduler.pending(0);
        const bool deferred=fixed?pacer.readyDeferred(ready,false,now):ready&&now>=quiet;
        if(drawn||deferred) {
            auto result=scheduler.present([](const S::Plan&) {},
                [&](const S::Plan& plan){
                    assert(plan.panel==0 && !ticket);
                    now+=0.1;
                    ticket=plan.ticket; due=(int(now/refresh)+1)*refresh;
                    return 0;
                },1);
            if(fixed) {
                const auto outcome=result==S::Result::queued?O::queued:
                    result==S::Result::busy?(scheduler.deferred(0)&&!scheduler.pending(0)?O::retry:O::waiting):
                    result==S::Result::idle?O::idle:O::drain;
                pacer.presented(outcome,now,unsigned(scheduler.pending(0)));
            } else if(result!=S::Result::queued) quiet=now+1000./60.;
            continue;
        }
        // poll: either a retained flip event or next real pacing deadline.
        const int delay=fixed?pacer.timeout(false,ready,now):std::max(1,int(std::ceil(quiet-now)));
        const double wake=delay<0?1e9:now+delay;
        if(ticket && due<=wake) {
            now=std::max(now,due);
            assert(scheduler.completed(0,ticket)); ticket=0;
            if(last>=0)run.maxGap=std::max(run.maxGap,due-last);
            last=due; ++run.flips; due=-1;
        } else {
            assert(delay>=0);
            now=wake;
        }
    }
    assert(run.loops<10000);
    return run;
}
int main() {
    HomeFramePacer p;
    // Pending-only busy waits for an actual completion, not global quiet.
    p.presented(O::waiting,10,1);
    assert(!p.canCompose(false,false,10));
    assert(p.timeout(false,false,10)==-1);
    assert(p.canCompose(true,false,10)); // explicit fresh input may use lower lane
    p.observe(0);
    assert(p.readyDeferred(true,false,10.1));
    assert(!p.canCompose(false,true,10.1)); // submit latest stable canvas first
    assert(p.canCompose(true,true,10.1));  // new input wins over stale deferred
    assert(!p.readyDeferred(true,true,10.1));
    p.presented(O::queued,10.2,1);
    p.presented(O::idle,11,1);
    assert(!p.canCompose(false,false,12));
    assert(p.canCompose(true,false,12));
    assert(p.readyDeferred(true,false,12)); // deferred bypasses idle guard
    // Actual EBUSY/EAGAIN alone retries with bounded 2/4/8/16 ms.
    double t=20;
    for(int wait:{2,4,8,16,16}) {
        p.presented(O::retry,t,0);
        assert(p.timeout(true,true,t)==wait);
        assert(!p.canPresent(t+wait-0.01));
        assert(p.canPresent(t+wait));
        t+=wait;
    }
    p.presented(O::retry,t,1);
    p.observe(0);
    assert(p.canPresent(t)); // valid completion resets backoff
    p.reset();
    assert(p.canCompose(false,false,t));
    // Trace bounded windows preserve pacing; no per-frame logging.
    for(int i=0;i<8;++i) {
        double at=1000.+i*2000.;
        assert(p.armTrace(at)); assert(!p.armTrace(at+1));
        p.composed(); p.deferred(); p.presented(O::queued,at+1,1); p.observe(0);
        HomeFramePacer::Trace trace;
        assert(!p.finishTrace(at+1499,trace));
        assert(p.finishTrace(at+1500,trace));
        assert(trace.attempts==1 && trace.composed==1 && trace.deferred==1 && trace.queued==1 && trace.events==1);
    }
    assert(!p.armTrace(20000));
    const auto old=simulate(false),updated=simulate(true);
    std::printf("Synthetic upper-only animation, lower static, 8 ms compose, 500 ms: old %u flips / %.3f ms max gap; event-priority %u flips / %.3f ms max gap\n",
           old.flips,old.maxGap,updated.flips,updated.maxGap);
    assert(old.flips>=14 && old.flips<=16 && old.maxGap>33);
    assert(updated.flips>=28 && updated.maxGap<17);
    puts("PASS pending/deferred/input priority, retry backoff, idle, bounded trace; synthetic timing only");
}

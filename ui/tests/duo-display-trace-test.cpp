#include "duo-display-trace.h"
#include <cassert>
#include <cstdio>
using banana::DuoDisplayTrace;
using View = DuoDisplayTrace::View;
int main()
{
    DuoDisplayTrace t;
    std::array<std::array<unsigned,2>,static_cast<unsigned>(View::count)> reports{};
    auto report = [&](View v, unsigned lane, const DuoDisplayTrace::Sample& s) {
        assert(lane < 2);
        assert(s.flips == DuoDisplayTrace::WindowFlips);
        assert(s.maxWork.composeUs==3200 && s.maxWork.copyUs==(lane?1200u:4300u));
        assert(s.maxWork.submitUs==800 && s.maxWork.sourceDamagePixels==(lane?5120u:6500u));
        if (v == View::independentHome && lane == 1) {
            assert(s.gaps==0 && !s.percentile(95) && !s.maxUs);
            assert(s.idleIntervals>=DuoDisplayTrace::WindowFlips-1);
        } else {
            const unsigned gap=v == View::settings ? 33334 : 16667;
            assert(s.percentile(50)==(gap+999)/1000 && s.percentile(95)==(gap+999)/1000);
            assert(s.maxUs==gap);
            assert(s.maxSequenceDelta==(v == View::settings ? 2u : 1u));
        }
        ++reports[static_cast<unsigned>(v)][lane];
    };
    auto run = [&](View v, unsigned lane, unsigned n, uint64_t start, unsigned gap, unsigned seqStep) {
        t.scope=v; t.composeUs=3200;
        for (unsigned i=0;i<n;++i){
            t.submit(lane,lane?1200:4300,800,lane?5120:6500);
            t.complete(lane,start+i*gap,UINT32_MAX-2u+i*seqStep,report);
        }
    };
    run(View::independentHome,0,60,1000000,16667,1);
    assert(t.reports==0);
    t.enabled=true;
    run(View::independentHome,0,900,2000000,16667,1);
    assert(t.reports==4); // top has spent its own Home budget only
    t.complete(0,17000000,500,report); // missing submission not sampled
    t.complete(9,17000000,500,report);
    assert(!t.lanes[0].stamp);
    run(View::independentHome,1,120,30000000,130000,8);
    assert(t.reports==8); // sparse bottom and top both get distinct bounded evidence
    run(View::independentLibrary,0,65,60000000,16667,1);
    run(View::settings,1,30,70000000,33334,2);
    assert(t.reports==11);
    t.submit(1); t.scope=View::pairedLibrary;
    t.complete(1,71100000,17,report);
    assert(t.lanes[1].last==View::settings); // scope belongs to accepted submission
    run(View::settings,1,12,1000000,33334,2);
    assert(t.lanes[1].sample.flips==12 && t.reports==11); // backward clock starts new sample
    t.reset();
    assert(t.reports==11 && t.enabled && !t.lanes[0].stamp && t.scope==View::off);
    run(View::independentHome,1,90,90000000,130000,8);
    assert(t.reports==11); // reset cannot renew per-lane quotas
    t.scope=View::independentHome; t.composeUs=3200;
    t.submit(0,4300,800,6500); // already queued: don't erase its identity
    t.rearmInteraction();
    assert(t.lanes[0].pending==View::independentHome && t.lanes[0].pendingWork.copyUs==4300);
    assert(t.reportsByViewLane[static_cast<unsigned>(View::settings)][1]==1);
    t.complete(0,100000000,1,report);
    run(View::independentHome,0,29,100016667,16667,1);
    // New interaction replenishes only independent-view budget.
    assert(t.reports==12);
    std::puts("PASS sparse lower lane, top cannot consume lower budget, view separation, timing and sequence, idle and clock guards");
}

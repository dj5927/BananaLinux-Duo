/* SPDX-License-Identifier: MIT */
#include <assert.h>
#include <stdio.h>
#include "duolite_present_trace.h"
int main(void)
{
    struct bf_duo_present_trace t=bf_duo_trace_start(true);
    bf_duo_trace_route(&t,10,false);
    bf_duo_trace_submit(&t,false,true,true); /* duplicate is not fresh */
    assert(!bf_duo_trace_ack(&t,true,false));
    bf_duo_trace_submit(&t,true,false,true); /* failed submit */
    assert(!bf_duo_trace_ack(&t,true,false));
    bf_duo_trace_submit(&t,true,true,false); /* no pending event */
    assert(!bf_duo_trace_ack(&t,true,false));
    bf_duo_trace_submit(&t,true,true,true);
    assert(!bf_duo_trace_ack(&t,true,true)); /* one of required dual flips, not done */
    assert(bf_duo_trace_ack(&t,true,false)==BF_DUO_FIRST_PRESENT);
    assert(!bf_duo_trace_ack(&t,true,false));
    bf_duo_trace_resume(&t);bf_duo_trace_submit(&t,true,true,true);
    bf_duo_trace_resume(&t); /* menu consumed stale pending frame */
    assert(!bf_duo_trace_ack(&t,true,false));
    bf_duo_trace_submit(&t,false,true,true);
    assert(!bf_duo_trace_ack(&t,true,false));
    bf_duo_trace_submit(&t,true,true,true);
    bf_duo_trace_route(&t,11,true); /* old DRM route cannot qualify */
    assert(!bf_duo_trace_ack(&t,true,false));
    bf_duo_trace_submit(&t,true,true,true);
    assert(!bf_duo_trace_ack(&t,false,false)); /* stale/nonmatching event */
    assert(!bf_duo_trace_ack(&t,true,false));
    bf_duo_trace_submit(&t,true,true,true);
    assert(bf_duo_trace_ack(&t,true,false)==BF_DUO_RESUME_PRESENT);
    assert(!bf_duo_trace_ack(&t,true,false));
    t=bf_duo_trace_start(false);bf_duo_trace_resume(&t);bf_duo_trace_submit(&t,true,true,true);
    assert(!bf_duo_trace_ack(&t,true,false));
    puts("PASS completed fresh-game first/resume trace, duplicate/stale/menu/route/dual pending/disabled negatives");
}

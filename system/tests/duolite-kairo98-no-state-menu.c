#define _GNU_SOURCE
// Compile with -I patched BananaFront src -ffunction-sections -fdata-sections
// and link lang.c, -Wl,--gc-sections -lm -lpthread.
#include <assert.h>
#include <stdio.h>
#include "menu.c"
static int scans=0, writes=0;
static void file(void* ctx,int slot,char* out,int size) {
    (void)ctx;(void)slot;scans++;snprintf(out,size,"/nonexistent-kairo98-fixture");
}
static int write_state(void* ctx,int slot) {(void)ctx;(void)slot;writes++;return 0;}
int main(void) {
    bmenu_host h={0};
    h.no_states=1;h.resume_on=1;h.state_file=file;h.save=write_state;h.load=write_state;
    bmenu_init(&h);
    assert(H.compact_pc98_pause && !H.resume_on && H.no_states);
    SL[0].used=1;SL[0].pic=malloc(4);last_slot=0;undo_ok=1;
    scan_slots(1);assert(scans==0 && !SL[0].used && !SL[0].pic && last_slot==-1 && !undo_ok);
    scr=SC_MAIN;sel_main=0;nav(0,1);assert(sel_main==3);
    nav(0,1);assert(sel_main==4);nav(0,-1);assert(sel_main==3);nav(0,-1);assert(sel_main==0);
    sel_main=1;activate();assert(scr==SC_MAIN);sel_main=2;activate();assert(scr==SC_MAIN);
    do_save(0);do_load(0);assert(!writes && !scans);
    h.no_states=0;h.compact_pc98_pause=1;bmenu_init(&h);assert(H.resume_on && !H.no_states);
    scan_slots(0);assert(scans==NSLOT);
    scr=SC_MAIN;sel_main=0;nav(0,1);assert(sel_main==1);nav(0,1);assert(sel_main==2);
    puts("PASS actual shared bmenu no-state scan/selection/actions and normal core paths unchanged");
}

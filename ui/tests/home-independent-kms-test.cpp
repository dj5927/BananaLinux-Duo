#include <chrono>
#include <array>
#include <cassert>
#include <cstdint>
#include <cerrno>
#include <cstdio>
#include <string>
#include <sys/mman.h>
#include <fcntl.h>
#include <unistd.h>
#include <vector>
#include <xf86drm.h>
#include <xf86drmMode.h>
#define private public
#include "kms.h"
#undef private
using namespace banana;
struct Event { uint32_t crtc,fb; void* data; };
static std::vector<Event> queued,events;
static int modesets=0, masters=0,errorCrtc=0,errorCode=0;
extern "C" int drmModePageFlip(int,uint32_t crtc,uint32_t fb,uint32_t flags,void* cookie) {
    assert(flags==DRM_MODE_PAGE_FLIP_EVENT);
    if (errorCrtc==(int)crtc) { errno=errorCode; return -1; }
    for (auto& e:queued) assert(e.crtc!=crtc);
    queued.push_back({crtc,fb,cookie});
    return 0;
}
extern "C" int drmHandleEvent(int fd,drmEventContextPtr ctx) {
    for (auto& e:events) ctx->page_flip_handler2(fd,0,0,0,e.crtc,e.data);
    events.clear(); return 0;
}
extern "C" int drmSetMaster(int) { ++masters; return 0; }
extern "C" int drmIsMaster(int) { return 1; }
extern "C" int drmModeSetCrtc(int,uint32_t,uint32_t,uint32_t,uint32_t,uint32_t*,int,drmModeModeInfoPtr) { ++modesets; return 0; }
static void emit(Display& d, int which) {
    const uint32_t crtc=d.p[which].crtc;
    for(auto i=queued.begin();i!=queued.end();++i) if(i->crtc==crtc) {
        events.push_back(*i);queued.erase(i);d.handleEvents();return;
    }
    assert(false);
}
int main() {
    Display d;int pipefd[2];assert(pipe(pipefd)==0);
    d.fd=pipefd[0];d.masterAtOpen=true;
    d.W=2;d.H=2;
    for(unsigned s=0;s<2;++s) {
        d.canvasW[s]=s?2:4; d.p[s].crtc=11+s; d.p[s].conn=21+s;
        d.p[s].width=2;d.p[s].height=s?2:4;d.p[s].rotation=s?0:270;
        for(unsigned b=0;b<2;++b) {
            auto& x=d.p[s].buf[b];x.fb=30+s*2+b;x.pitch=8;x.size=8*d.p[s].height;
            x.map=(uint8_t*)mmap(nullptr,x.size,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
            assert(x.map!=MAP_FAILED);
        }
    }
    d.p[0].conn=0;
    assert(!d.verifiedDuoMenuProfile()); // incomplete output identity stays paired
    d.p[0].conn=1; d.p[1].conn=2;
    assert(d.verifiedDuoMenuProfile());
    d.p[1].rotation=270;
    assert(!d.verifiedDuoMenuProfile());
    d.p[1].rotation=0;
    uint32_t top[]={1,2,3,4,5,6,7,8},bot[]={11,12,13,14};
    const uint32_t* screens[]={top,bot};
    Damage all[]={{0,0,4,2},{0,0,2,2}},empty[2]={};
    assert(d.homeCanDraw()&&d.presentHome(screens,all,true)&&queued.size()==2);
    assert(queued[0].crtc==12 && queued[1].crtc==11); // lower CRTC queued before tall upper's scanout
    assert(((uint32_t*)d.p[0].buf[1].map)[0]==4 && ((uint32_t*)d.p[0].buf[1].map)[7]==5);
    const Event oldTop=queued[1];
    const unsigned both=d.independentPendingMask();
    assert(both==3 && d.verifiedDuoMenuProfile());
    events.push_back({12,oldTop.fb,oldTop.data}); d.handleEvents();
    assert(d.independentPendingMask()==both); // misrouted event is not a release
    emit(d,0);
    assert(d.independentPendingMask()==2 && (both & ~d.independentPendingMask())==1);
    top[0]=17; bot[0]=55; bot[1]=99;
    assert(d.presentHome(screens,all,true)&&queued.size()==2);
    // Older queued lower buffer is unmodified during a newer upper frame.
    assert(((uint32_t*)d.p[1].buf[1].map)[0]==11);
    assert(((uint32_t*)d.p[1].buf[0].map)[0]==0);
    emit(d,1);
    assert(d.presentHome(screens,empty,true)&&queued.size()==2);
    assert(((uint32_t*)d.p[1].buf[0].map)[0]==55);
    assert(((uint32_t*)d.p[1].buf[0].map)[1]==99);
    // Opposite timing: while the upper is slow, the bottom remains writable
    // and queues its newest damage, never reusing the upper's pending BO.
    emit(d,1);
    Damage onlyLower[]={{},{1,1,2,2}};
    bot[3]=111;
    assert(d.homeCanDraw() && d.independentPendingMask()==1);
    assert(d.presentHome(screens,onlyLower,true) && d.independentPendingMask()==3);
    assert(((uint32_t*)d.p[1].buf[1].map)[3]==111);
    events.push_back(oldTop);
    for(const auto& q:queued) if(q.crtc==11) events.push_back({12,q.fb,q.data});
    d.handleEvents();
    assert(d.homeFlip.pending(0) && d.homeFlip.pending(1));
    assert(d.lease(0)==-1 && modesets==0 && masters==0); // timed-out handoff makes no modeset
    d.blank();
    assert(modesets==0 && masters==0); // timed-out blank cannot overwrite BOs
    assert(!d.present(screens,empty));  // cannot cross legacy fallback yet
    emit(d,1);emit(d,0);
    assert(d.leaveHome(false)&&!d.homeActive&&!d.flipPending());
    assert(d.present(screens,empty)); // correct legacy restoration after full drain
    emit(d,0);emit(d,1);
    assert(!d.flipPending());

    // Gameplay owns only upper; even full damage must access/flip only DP-1.
    d.p[0].connName="DSI-1"; d.p[1].connName="DP-1";
    d.leased=0; d.singleLessee=7;
    assert(!d.verifiedDuoTopLeaseProfile()); // until physical mode matches
    d.originalMenu(true); assert(!d.originalMenuActive());
    d.p[0].width=1080; d.p[0].height=1920; d.p[1].width=1280; d.p[1].height=960;
    assert(d.verifiedDuoTopLeaseProfile());
    assert(d.lease(1)==-1);
    // Install small file-backed shadow BOs; borrow is explicit and never
    // modifies the guest-retained/previous menu buffer.
    d.originalPanel.width=2; d.originalPanel.height=4; d.originalPanel.rotation=270;
    for (unsigned i=0;i<2;++i) {
        auto& buf=d.originalPanel.buf[i]; buf.fb=90+i; buf.pitch=8; buf.size=32;
        buf.map=(uint8_t*)mmap(nullptr,buf.size,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
        assert(buf.map!=MAP_FAILED);
    }
    d.originalMenu(true); assert(d.originalMenuActive());
    d.p[0].width=2; d.p[0].height=4; d.p[1].width=2; d.p[1].height=2;
    const auto retained=((uint32_t*)d.p[0].buf[d.p[0].front].map)[0];
    assert(d.present(screens,all));
    assert(queued.size()==1 && queued[0].crtc==11 && queued[0].fb==91);
    assert(((uint32_t*)d.p[0].buf[d.p[0].front].map)[0]==retained);
    emit(d,0);
    d.originalMenu(false); assert(!d.originalMenuActive());
    assert(d.present(screens,all));
    assert(queued.size()==1 && queued[0].crtc==12);
    emit(d,1);
    assert(!d.flipPending());
    d.leased=-1; d.singleLessee=0;

    d.homeDisabled=false;
    errorCrtc=11;errorCode=EINVAL;
    assert(d.presentHome(screens,all,true)); // native lower already queued before top refusal
    assert(d.homeDisabled && modesets==0 && masters==0 && d.homeFlip.pending(1));
    assert(!d.leaveHome(false));
    emit(d,1);
    assert(d.leaveHome(false)&&modesets==0);
    errorCrtc=12;
    d.homeDisabled=false;
    assert(!d.presentHome(screens,all,true)); // a lower error cannot submit an unrelated stale upper
    assert(queued.empty() && d.leaveHome(false));
    errorCrtc=0;errorCode=0;
    d.homeDisabled=false;assert(d.presentHome(screens,all,true));
    using O=HomeFramePacer::Outcome;
    assert(d.homePresentOutcome()==O::queued);
    // Arm while the old frame is still queued: stale completions cannot
    // complete the post-resume receipt, even though ownership drains.
    d.duoTrace.enabled=true;
    const auto origin=std::chrono::steady_clock::now().time_since_epoch();
    const uint64_t stamp=std::chrono::duration_cast<std::chrono::microseconds>(origin).count();
    d.firstPresentTrace.arm(DuoFirstPresentTrace::Kind::resume,stamp,stamp,false);
    emit(d,1);emit(d,0);
    assert(d.firstPresentTrace.active());
    assert(d.presentHome(screens,all,true));
    emit(d,1); assert(d.firstPresentTrace.active());
    emit(d,0); assert(!d.firstPresentTrace.active());
    d.duoTrace.enabled=false;
    Damage onlyUpper[]={{0,0,1,1},{}};
    assert(d.presentHome(screens,onlyUpper,true));
    top[0]=123;
    assert(!d.presentHome(screens,onlyUpper,true) && d.homePresentOutcome()==O::waiting);
    assert(d.independentPendingMask()==1 && !d.homeHasWork());
    emit(d,0);
    assert(d.homeHasWork() && d.presentHome(screens,empty,true) && d.homePresentOutcome()==O::queued);
    emit(d,0);
    assert(!d.presentHome(screens,empty,true) && d.homePresentOutcome()==O::idle);
    errorCrtc=11;errorCode=EBUSY;
    assert(!d.presentHome(screens,onlyUpper,true) && d.homePresentOutcome()==O::retry && d.homeHasWork());
    errorCrtc=0;errorCode=0;
    assert(d.presentHome(screens,empty,true));emit(d,0);
    assert(d.presentHome(screens,all,true));
    const int oldfd=d.pollFd();
    d.close(); // no event: actual fd is revoked before any mapped plane is released
    assert(!d.isOpen()&&!d.flipPending()&&fcntl(oldfd,F_GETFD)==-1&&errno==EBADF);
    close(pipefd[1]);
    puts("PASS actual Display production path: two lanes, stale event, timed-out lease/blank, drained fallback, EINVAL, FD revoke before queued BO cleanup.");
}

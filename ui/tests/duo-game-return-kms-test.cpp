#include <chrono>
#include <cassert>
#include <cerrno>
#include <cstdlib>
#include <string>
#include <sys/mman.h>
#include <unistd.h>
#include <vector>
#include <xf86drm.h>
#include <xf86drmMode.h>
#define private public
#include "kms.h"
#undef private

using namespace banana;
struct Event { uint32_t crtc, fb; void* data; };
static std::vector<Event> pending, received;
static std::vector<uint32_t> fbSet;
static bool master=true, rosterError=false, oldLease=false;
static int failFlip=0, failSet=0;
static uint32_t bottomFb=0,upperFb=0;
static int flipErr=EBUSY;

extern "C" int drmIsMaster(int) { return master; }
extern "C" drmModeLesseeListPtr drmModeListLessees(int) {
    if (rosterError) return nullptr;
    auto* ids=static_cast<drmModeLesseeListPtr>(calloc(1,sizeof(drmModeLesseeListRes)+sizeof(uint32_t)));
    ids->count=oldLease ? 1 : 0;
    if (oldLease) ids->lessees[0]=91;
    return ids;
}
extern "C" drmModeCrtcPtr drmModeGetCrtc(int, uint32_t id) {
    assert(id==11 || id==12);
    auto* c=static_cast<drmModeCrtcPtr>(calloc(1,sizeof(drmModeCrtc)));
    c->mode_valid=id==12 || upperFb; c->buffer_id=id==12?bottomFb:upperFb; return c;
}
extern "C" int drmModeSetCrtc(int,uint32_t crtc,uint32_t fb,uint32_t,uint32_t,uint32_t*,int,drmModeModeInfoPtr) {
    assert(fb); // No black/prelaunch/blank modeset requested.
    if (failSet==(int)crtc) { errno=EINVAL; return -1; }
    fbSet.push_back(fb);
    if(crtc==11) upperFb=fb; else bottomFb=fb;
    return 0;
}
extern "C" int drmModePageFlip(int,uint32_t crtc,uint32_t fb,uint32_t flags,void* data) {
    assert(fb && flags==DRM_MODE_PAGE_FLIP_EVENT && ((reinterpret_cast<uintptr_t>(data)&3u)==3u || (reinterpret_cast<uintptr_t>(data)&7u)==4u));
    if (failFlip==(int)crtc) { errno=flipErr; return -1; }
    pending.push_back({crtc,fb,data}); return 0;
}
extern "C" int drmHandleEvent(int fd,drmEventContextPtr c) {
    for (const auto& e:received) c->page_flip_handler2(fd,30,123,123,e.crtc,e.data);
    received.clear(); return 0;
}

static void emit(Display& d, Event ev) {
    if (ev.crtc==12) bottomFb=ev.fb;
    if (ev.crtc==11) upperFb=ev.fb;
    received.push_back(ev);
    d.handleEvents();
}

int main()
{
    int fds[2]; assert(pipe(fds)==0);
    Display d; d.fd=fds[0]; d.masterAtOpen=true; d.leased=0; d.singleLessee=91;
    d.W=1280; d.H=960; d.canvasW[0]=1707; d.canvasW[1]=1280;
    for (int lane=0;lane<2;++lane) {
        auto& p=d.p[lane];
        p.conn=lane+21; p.crtc=lane+11; p.connName=lane ? "DP-1" : "DSI-1";
        p.width=lane ? 1280 : 1080; p.height=lane ? 960 : 1920; p.rotation=lane ? 0 : 270;
        for (int slot=0;slot<2;++slot) {
            auto& b=p.buf[slot]; b.fb=51+lane*2+slot; b.pitch=p.width*4+16; b.size=b.pitch*p.height;
            b.map=static_cast<uint8_t*>(mmap(nullptr,b.size,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0));
            assert(b.map!=MAP_FAILED);
            *reinterpret_cast<uint32_t*>(b.map)=0xffa1a1a1u; // stale marker
        }
    }
    std::vector<uint32_t> top(size_t(1707)*960,0xff123456u),bot(size_t(1280)*960,0xff334455u);
    const uint32_t* src[]={top.data(),bot.data()};
    Damage fresh[]={{0,0,1707,960},{0,0,1280,960}};
    master=false; assert(!d.beginDuoGameReturn()); master=true;
    rosterError=true; assert(!d.beginDuoGameReturn()); rosterError=false;
    oldLease=true; assert(!d.beginDuoGameReturn()); oldLease=false;
    bottomFb=18; assert(!d.beginDuoGameReturn()); bottomFb=d.p[1].buf[0].fb;
    d.p[1].connName="DSI-2"; assert(!d.beginDuoGameReturn()); d.p[1].connName="DP-1";
    assert(!d.presentFreshDuo(src)); // cannot bypass outstanding lease via fallback method
    assert(pending.empty() && fbSet.empty() && d.p[1].front==0);
    assert(d.duoFbneoOwnerReady());
    assert(!d.presentDuoFbneoLower(bot.data(),0));
    assert(d.presentDuoFbneoLower(bot.data(),88) && pending.size()==1 && pending[0].crtc==12);
    assert(!d.presentDuoFbneoLower(bot.data(),89) && d.takeDuoFbneoLowerAck()==0);
    const auto split=pending[0]; received.push_back({11,split.fb,split.data});d.handleEvents();
    assert(!d.takeDuoFbneoLowerAck() && d.flipPending());
    emit(d,split); pending.clear();assert(d.takeDuoFbneoLowerAck()==88 && !d.flipPending());
    assert(d.takeDuoFbneoLowerAck()==0 && fbSet.empty());
    // Rest of old return test expects initial bank 0 as front.
    d.p[1].front=0;bottomFb=d.p[1].buf[0].fb;
    assert(d.beginDuoGameReturn() && d.leased==-1 && fbSet.empty());
    auto arm=[&] {
        const auto stamp=std::chrono::duration_cast<std::chrono::microseconds>(
            std::chrono::steady_clock::now().time_since_epoch()).count();
        d.firstPresentTrace.arm(DuoFirstPresentTrace::Kind::gameReturn,stamp,stamp,false);
    };
    arm();
    assert(d.present(src,fresh) && pending.size()==2 && fbSet.empty());
    assert(*reinterpret_cast<const uint32_t*>(d.p[0].buf[1].map)==top[0]);
    assert(*reinterpret_cast<const uint32_t*>(d.p[1].buf[1].map)==bot[0]);
    const auto u=pending[0], l=pending[1];
    emit(d,{l.crtc,u.fb,u.data}); assert(!d.finishOriginalReturn()); // wrong CRTC
    emit(d,l); assert(!d.finishOriginalReturn() && d.firstPresentTrace.active()); // one panel isn't success
    emit(d,u); assert(d.finishOriginalReturn() && !d.flipPending() && !d.firstPresentTrace.active());
    pending.clear();

    // A refused upper flip cannot let a fallback modeset jump an in-flight lower.
    d.leased=0; d.singleLessee=91; bottomFb=d.p[1].buf[d.p[1].front].fb;
    assert(d.beginDuoGameReturn());
    failFlip=11;
    assert(d.present(src,fresh) && pending.size()==1 && pending[0].crtc==12);
    assert(!d.presentFreshDuo(src) && fbSet.empty());
    emit(d,pending[0]); pending.clear();
    assert(!d.finishOriginalReturn());
    assert(!d.finishDuoUpperModeset()); // EBUSY is not an inactive witness
    d.resetOriginalReturn(); // simulate new fd after drained close/open
    failFlip=0;
    top[0]=0xff125566u; bot[0]=0xff226644u;
    arm();
    assert(d.presentFreshDuo(src) && fbSet.size()==2 && pending.empty() && !d.firstPresentTrace.active());
    assert(fbSet[0]==d.p[1].buf[d.p[1].front].fb && fbSet[1]==d.p[0].buf[d.p[0].front].fb);
    assert(*reinterpret_cast<const uint32_t*>(d.p[1].buf[d.p[1].front].map)==bot[0]);
    // Only exact fresh lower event plus a missing upper FB permits
    // an upper-only modeset. The old lower framebuffer remains active.
    fbSet.clear();
    d.leased=0; d.singleLessee=91; bottomFb=d.p[1].buf[d.p[1].front].fb; upperFb=0;
    assert(d.beginDuoGameReturn());
    failFlip=11; flipErr=EINVAL;
    arm();
    assert(d.present(src,fresh) && pending.size()==1);
    assert(!d.finishDuoUpperModeset() && fbSet.empty());
    emit(d,pending[0]); pending.clear();
    uint32_t savedLower=bottomFb; bottomFb=9999;
    assert(!d.finishDuoUpperModeset() && fbSet.empty());
    bottomFb=savedLower;
    upperFb=9999;
    assert(!d.finishDuoUpperModeset() && fbSet.empty());
    upperFb=0;
    assert(d.finishDuoUpperModeset() && fbSet.size()==1 && bottomFb==savedLower && !d.firstPresentTrace.active());
    assert(fbSet[0]==d.p[0].buf[d.p[0].front].fb);
    failFlip=0; failSet=11;
    assert(!d.presentFreshDuo(src) && !d.frameSubmitted());
    d.close(); close(fds[1]);
    puts("PASS retained Duo top lease and fresh both-CRTC return, refusal/ticket handling and nonblank modeset fallback");
}

#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <sstream>
#include <vector>
#include <algorithm>
#include <cmath>
#include <string_view>
#include <unistd.h>
#include <xf86drm.h>
#include <xf86drmMode.h>
#define private public
#include "kms.h"
#include "duo-gbads-owner.h"
#undef private
using namespace banana;
static bool master=true,reject=false,wrongRoster=false;
static uint32_t activeFb=101, callbackCrtc=12;
static uintptr_t submitted=0, callbackToken=0;
static unsigned calls=0;
extern "C" int drmIsMaster(int){return master;}
extern "C" drmModeLesseeListPtr drmModeListLessees(int){
 auto *r=(drmModeLesseeListPtr)calloc(1,sizeof(drmModeLesseeList)+sizeof(uint32_t));
 r->count=1;r->lessees[0]=wrongRoster?99:42;return r;
}
extern "C" drmModeCrtcPtr drmModeGetCrtc(int,uint32_t crtc){
 assert(crtc==12);auto *c=(drmModeCrtcPtr)calloc(1,sizeof(drmModeCrtc));
 c->crtc_id=crtc;c->mode_valid=1;c->buffer_id=activeFb;return c;
}
extern "C" int drmModePageFlip(int,uint32_t crtc,uint32_t fb,uint32_t flags,void* cookie){
 assert(crtc==12&&flags==DRM_MODE_PAGE_FLIP_EVENT);++calls;
 if(reject)return -1;
 submitted=(uintptr_t)cookie;activeFb=fb;return 0;
}
extern "C" int drmHandleEvent(int fd,drmEventContextPtr ctx){
 ctx->page_flip_handler2(fd,1,0,0,callbackCrtc,(void*)callbackToken);return 0;
}
static InputEvent touch(InputEvent::Type type,int screen=1,int id=2,float x=12,float y=34){
 InputEvent e{};e.type=type;e.screen=screen;e.touchId=id;e.touchPrimary=true;e.x=x;e.y=y;return e;
}
int main(){
 assert(!DuoGbadsOwner::qualified());
 assert(DuoGbadsOwner::exactRoute("/usr/libexec/banana/run-gbads-lite %ROM%"));
 assert(!DuoGbadsOwner::exactRoute("/usr/libexec/banana/run-gbads-lite bad %ROM%"));
 assert(DuoGbadsOwner::stockRoute("banana-perf; exec /usr/libexec/banana/run-gbads '/data/store/apps/gbads/launch.sh' %ROM%"));
 assert(!DuoGbadsOwner::stockRoute("/usr/libexec/banana/run-retroarch gpsp %ROM%"));
 int pp[2];assert(!pipe(pp));Display d;d.fd=pp[0];d.masterAtOpen=true;d.leased=0;d.singleLessee=42;d.leasedPrimary=31;
 d.W=1280;d.H=960;d.canvasW[0]=1920;d.canvasW[1]=1280;
 std::vector<uint32_t> front(GBADS_LOWER_PIXELS),back(GBADS_LOWER_PIXELS,0xdeadbeef),src(GBADS_LOWER_PIXELS,0xff123456);
 for(int i=0;i<2;i++){
  auto &p=d.p[i];p.conn=21+i;p.crtc=11+i;p.connName=i?"DP-1":"DSI-1";p.width=i?1280:1080;p.height=i?960:1920;p.rotation=i?0:270;
 }
 d.p[1].buf[0].fb=101;d.p[1].buf[0].pitch=1280*4;d.p[1].buf[0].map=(uint8_t*)front.data();
 d.p[1].buf[1].fb=102;d.p[1].buf[1].pitch=1280*4;d.p[1].buf[1].map=(uint8_t*)back.data();
 assert(d.duoGbadsOwnerReady());
 master=false;assert(!d.presentDuoGbadsLower(src.data())&&calls==0);master=true;
 wrongRoster=true;assert(!d.presentDuoGbadsLower(src.data())&&calls==0);wrongRoster=false;
 d.p[1].connName="DSI-2";assert(!d.presentDuoGbadsLower(src.data()));d.p[1].connName="DP-1";
 d.duoLeased=true;assert(!d.presentDuoGbadsLower(src.data()));d.duoLeased=false;
 d.duoFbneoAck=10;assert(!d.presentDuoGbadsLower(src.data()));d.duoFbneoAck=0;
 reject=true;assert(!d.presentDuoGbadsLower(src.data())&&!d.flipPending()&&d.p[1].front==0);reject=false;
 // Actual copy and real dispatch function, with only DRM calls mocked.
 auto token=d.presentDuoGbadsLower(src.data());
 assert(token&&!(token&7)&&d.flipPending()&&submitted==token&&back.front()==src.front()&&back.back()==src.back());
 assert(!d.presentDuoGbadsLower(src.data())&&!d.takeDuoGbadsLowerAck());
 callbackCrtc=11;callbackToken=token;d.handleEvents();assert(d.flipPending()&&!d.takeDuoGbadsLowerAck());
 callbackCrtc=0;d.handleEvents();assert(d.flipPending());
 callbackCrtc=12;callbackToken=token+8;d.handleEvents();assert(d.flipPending());
 callbackToken=token;d.handleEvents();assert(!d.flipPending()&&d.takeDuoGbadsLowerAck()==token&&!d.takeDuoFbneoLowerAck());
 d.handleEvents();assert(!d.takeDuoGbadsLowerAck());
 // Session state with real memfd protocol and actual Display submission.
 DuoGbadsOwner session;assert(session.create(0));
 auto &o=session.owner;
 assert(gbads_lower_attach(o.transport,o.generation));
 assert(session.step(d,1,true));
 assert(gbads_lower_publish(o.transport,o.generation,1,src.data(),1280*4,src.size()*4));
 assert(session.step(d,2,true));assert(d.flipPending());
 session.input(touch(InputEvent::TOUCH_DOWN,0)); // top ignored
 session.input(touch(InputEvent::TOUCH_DOWN)); // before display blocked
 struct gbads_touch ev{};
 assert(!gbads_lower_touch_take(o.transport,o.generation,&ev));
 callbackToken=submitted;callbackCrtc=12;d.handleEvents();assert(session.step(d,3,true));
 session.input(touch(InputEvent::TOUCH_UP));assert(!gbads_lower_touch_take(o.transport,o.generation,&ev));
 session.input(touch(InputEvent::TOUCH_DOWN));assert(gbads_lower_touch_take(o.transport,o.generation,&ev)&&ev.kind==GBADS_DOWN&&ev.x==12);
 session.input(touch(InputEvent::TOUCH_MOVE)); // unchanged, no duplicate
 assert(!gbads_lower_touch_take(o.transport,o.generation,&ev));
 session.suspendBoundary();assert(session.step(d,4,false));assert(session.step(d,5,true));
 assert(gbads_lower_publish(o.transport,o.generation,2,src.data(),1280*4,src.size()*4));
 assert(session.step(d,6,true));callbackToken=submitted;d.handleEvents();assert(session.step(d,7,true));
 session.input(touch(InputEvent::TOUCH_MOVE));assert(!gbads_lower_touch_take(o.transport,o.generation,&ev));
 session.input(touch(InputEvent::TOUCH_UP));session.input(touch(InputEvent::TOUCH_DOWN));
 assert(gbads_lower_touch_take(o.transport,o.generation,&ev)&&ev.kind==GBADS_DOWN);
 // A lost flip never hands scanout back. Transport fails but Display retains pending.
 assert(gbads_lower_publish(o.transport,o.generation,3,src.data(),1280*4,src.size()*4));
 assert(session.step(d,8,true)&&d.flipPending());assert(!session.step(d,259,true)&&d.flipPending());
 session.revoke();callbackToken=submitted;d.handleEvents();assert(!d.flipPending());
 d.takeDuoGbadsLowerAck();
 DuoGbadsOwner silent;assert(silent.create(1000));
 assert(gbads_lower_attach(silent.owner.transport,silent.owner.generation));
 assert(silent.step(d,1000,true)&&!silent.step(d,4001,true));silent.revoke();
 ::close(pp[0]);::close(pp[1]);d.fd=-1;
 puts("PASS actual GBADS DP-1 dispatch/geometry, exact ACK, source frame and touch epoch, timeout with pending scanout retained");
}

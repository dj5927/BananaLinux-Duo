#include <cassert>
#include <cstdlib>
#include <cstring>
#include <string>
#include <unistd.h>
#include <xf86drm.h>
#include <xf86drmMode.h>
#define private public
#include "kms.h"
#undef private
using namespace banana;
static bool master=true, reject=false, missing=false, wrong=false, rosterError=false, sticky=false, active=false;
static unsigned creates=0;
extern "C" int drmIsMaster(int){return master;}
extern "C" int drmSetClientCap(int,uint64_t,uint64_t){return 0;}
extern "C" drmModeResPtr drmModeGetResources(int){
    auto* v=(drmModeResPtr)calloc(1,sizeof(drmModeRes));
    v->count_crtcs=2;v->crtcs=(uint32_t*)calloc(2,sizeof(uint32_t));v->crtcs[0]=11;v->crtcs[1]=12;return v;
}
extern "C" drmModePlaneResPtr drmModeGetPlaneResources(int){
    auto* v=(drmModePlaneResPtr)calloc(1,sizeof(drmModePlaneRes));
    v->count_planes=missing?1:2;v->planes=(uint32_t*)calloc(2,sizeof(uint32_t));v->planes[0]=31;v->planes[1]=32;return v;
}
extern "C" drmModePlanePtr drmModeGetPlane(int,uint32_t id){
    auto* v=(drmModePlanePtr)calloc(1,sizeof(drmModePlane));
    v->plane_id=id;v->possible_crtcs=id==31?1:2;v->crtc_id=id==31?11:12;return v;
}
extern "C" drmModeObjectPropertiesPtr drmModeObjectGetProperties(int,uint32_t id,uint32_t ty){
    assert(ty==DRM_MODE_OBJECT_PLANE&&(id==31||id==32));
    auto* v=(drmModeObjectPropertiesPtr)calloc(1,sizeof(drmModeObjectProperties));
    v->count_props=1;v->props=(uint32_t*)calloc(1,sizeof(uint32_t));v->props[0]=1;
    v->prop_values=(uint64_t*)calloc(1,sizeof(uint64_t));v->prop_values[0]=DRM_PLANE_TYPE_PRIMARY;return v;
}
extern "C" drmModePropertyPtr drmModeGetProperty(int,uint32_t){
    auto* p=(drmModePropertyPtr)calloc(1,sizeof(drmModePropertyRes));strcpy(p->name,"type");return p;
}
extern "C" int drmModeCreateLease(int fd,const uint32_t* ids,int n,int flags,uint32_t* lid){
    ++creates;const uint32_t exact[]={21,11,31};
    assert(n==3 && flags==0 && !memcmp(ids,exact,sizeof exact));
    if(reject)return -1;*lid=42;active=true;return dup(fd);
}
extern "C" drmModeObjectListPtr drmModeGetLease(int){
    auto* r=(drmModeObjectListPtr)calloc(1,sizeof(drmModeObjectListRes)+3*sizeof(uint32_t));
    r->count=3;r->objects[0]=21;r->objects[1]=11;r->objects[2]=wrong?32:31;return r;
}
extern "C" drmModeLesseeListPtr drmModeListLessees(int){
    if(rosterError)return nullptr;
    auto* r=(drmModeLesseeListPtr)calloc(1,sizeof(drmModeLesseeListRes)+sizeof(uint32_t));
    r->count=active?1:0;if(active)r->lessees[0]=42;return r;
}
extern "C" int drmModeRevokeLease(int,uint32_t id){assert(id==42);if(sticky)return -1;active=false;return 0;}
int main(){
    int pipefd[2];assert(pipe(pipefd)==0);
    Display d;d.fd=pipefd[0];d.masterAtOpen=true;
    for(int lane=0;lane<2;lane++){
        auto& p=d.p[lane];p.conn=21+lane;p.crtc=11+lane;p.connName=lane?"DP-1":"DSI-1";
        p.width=lane?1280:1080;p.height=lane?960:1920;p.rotation=lane?0:270;
    }
    assert(d.duoEasyRpgReady() && !d.verifiedDuoTopLeaseProfile());
    master=false;assert(!d.duoEasyRpgReady()&&d.leaseEasyRpg()==-1&&creates==0);master=true;
    d.p[1].connName="DSI-2";assert(!d.duoEasyRpgReady()&&d.leaseEasyRpg()==-1);d.p[1].connName="DP-1";
    active=true;assert(!d.duoEasyRpgReady()&&d.leaseEasyRpg()==-1);active=false;
    rosterError=true;assert(!d.duoEasyRpgReady()&&d.leaseEasyRpg()==-1);rosterError=false;
    d.pending=1;assert(d.leaseEasyRpg()==-1&&creates==0);d.pending=0;
    missing=true;assert(d.leaseEasyRpg()==-1&&creates==0);missing=false;
    reject=true;assert(d.leaseEasyRpg()==-1&&creates==1&&d.leased<0);reject=false;
    wrong=true;assert(d.leaseEasyRpg()==-1&&creates==2&&d.leased<0&&d.duoEasyRpgReady());wrong=false;
    int child=d.leaseEasyRpg();assert(child>=0 && creates==3 && d.verifiedDuoTopLeaseProfile());
    assert(!d.duoEasyRpgReady() && d.leased==0 && !d.duoLeased && d.leasedOverlay==0&&d.singleLessee==42);
    assert(d.leaseEasyRpg()==-1&&creates==3);
    close(child);active=false;
    Display failed;
    failed.fd=dup(pipefd[0]);failed.masterAtOpen=true;
    for(int lane=0;lane<2;++lane){
        auto& f=failed.p[lane];const auto& p=d.p[lane];
        f.conn=p.conn;f.crtc=p.crtc;f.connName=p.connName;f.width=p.width;f.height=p.height;f.rotation=p.rotation;
    }
    // A candidate with a mismatched object list must never be returned to the
    // caller/fork even if kernel revoke cannot confirm release.
    wrong=true;sticky=true;
    assert(failed.leaseEasyRpg()==-1 && !failed.isOpen() && failed.leased==-1);
    close(pipefd[1]);close(pipefd[0]);d.fd=-1;
    puts("PASS exact EasyRPG preflight and top-only live lease: no early false rejection, lower never leased, wrong objects revoked");
}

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
static bool master=true, reject=false, missing=false;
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
    ++creates;const uint32_t exact[]={21,11,31,22,12,32};
    assert(n==6 && flags==0 && !memcmp(ids,exact,sizeof exact));
    if(reject)return -1;*lid=42;return dup(fd);
}
int main(){
    int pipefd[2];assert(pipe(pipefd)==0);
    Display d;d.fd=pipefd[0];d.masterAtOpen=true;
    for(int lane=0;lane<2;lane++){
        auto& p=d.p[lane];p.conn=21+lane;p.crtc=11+lane;p.connName=lane?"DP-1":"DSI-1";
        p.width=lane?1280:1080;p.height=lane?960:1920;p.rotation=lane?0:270;
    }
    master=false;assert(d.leaseNativeNds()==-1&&creates==0);master=true;
    d.p[1].connName="DSI-2";assert(d.leaseNativeNds()==-1&&creates==0);d.p[1].connName="DP-1";
    d.pending=1;assert(d.leaseNativeNds()==-1&&creates==0);d.pending=0;
    missing=true;assert(d.leaseNativeNds()==-1&&creates==0);missing=false;
    reject=true;assert(d.leaseNativeNds()==-1&&creates==1&&d.leased<0&&!d.duoLeased);reject=false;
    int child=d.leaseNativeNds();assert(child>=0 && creates==2 && d.duoLeased && d.panelLeased(0)&&d.panelLeased(1));
    assert(d.leasedOverlay==0&&d.singleLessee==42);
    assert(d.leaseNativeNds()==-1&&creates==2);
    close(child);close(pipefd[1]);close(pipefd[0]);d.fd=-1;
    puts("PASS actual Display::leaseNativeNds mock: exact six objects, failures closed, two panels exclusively leased");
}

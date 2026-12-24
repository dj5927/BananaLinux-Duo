// SPDX-License-Identifier: MIT
// Source-only native lease readback. No lease creation, master takeover, modeset,
// input grab, firmware, data writes or launch. Deliberately not installed yet.
#include "sm7750-game-lease-contract.h"
#include "retroid_display_profiles.h"
#include <xf86drm.h>
#include <xf86drmMode.h>
#include <sys/stat.h>
#include <sys/statfs.h>
#include <sys/statvfs.h>
#include <linux/magic.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdlib>
#include <cstring>
#include <cstdio>
#include <memory>
#include <vector>
using namespace banana;
namespace {
template<typename T, void(*Free)(T*)> using Ptr=std::unique_ptr<T,decltype(Free)>;
bool rootReadonly() {
    struct statfs fs{};struct statvfs mount{};
    return !statfs("/",&fs) && fs.f_type==SQUASHFS_MAGIC && !statvfs("/",&mount) &&
        (mount.f_flag&ST_RDONLY);
}
bool planeType(int fd,uint32_t id,uint32_t& type) {
    Ptr<drmModeObjectProperties,drmModeFreeObjectProperties> props(
        drmModeObjectGetProperties(fd,id,DRM_MODE_OBJECT_PLANE),drmModeFreeObjectProperties);
    if(!props)return false;
    bool found=false;
    for(uint32_t i=0;i<props->count_props;i++){
        Ptr<drmModePropertyRes,drmModeFreeProperty> p(drmModeGetProperty(fd,props->props[i]),drmModeFreeProperty);
        if(p && !strcmp(p->name,"type")){
            if(found || props->prop_values[i]>2)return false;
            type=uint32_t(props->prop_values[i]);found=true;
        }
    }
    return found;
}
bool check(int fd,const RetroidDisplayProfile& profile) {
    struct stat st{};
    if(fstat(fd,&st)||!S_ISCHR(st.st_mode)||drmGetNodeTypeFromFd(fd)!=DRM_NODE_PRIMARY)return false;
    if(drmSetClientCap(fd,DRM_CLIENT_CAP_UNIVERSAL_PLANES,1))return false;
    std::unique_ptr<drmModeObjectListRes,decltype(&drmFree)> roster(drmModeGetLease(fd),&drmFree);
    if(!roster || roster->count<3 || roster->count>4)return false; // full/master roster denied
    Ptr<drmModeRes,drmModeFreeResources> res(drmModeGetResources(fd),drmModeFreeResources);
    if(!res || res->count_connectors!=1 || res->count_crtcs!=1)return false;
    uint32_t cid=res->connectors[0],crtc=res->crtcs[0];
    Ptr<drmModeConnector,drmModeFreeConnector> conn(drmModeGetConnectorCurrent(fd,cid),drmModeFreeConnector);
    Ptr<drmModeCrtc,drmModeFreeCrtc> active(drmModeGetCrtc(fd,crtc),drmModeFreeCrtc);
    if(!conn || !active || conn->connection!=DRM_MODE_CONNECTED ||
        conn->connector_type!=DRM_MODE_CONNECTOR_DSI || conn->connector_type_id!=1 ||
        !active->mode_valid || !conn->encoder_id)return false;
    Ptr<drmModeEncoder,drmModeFreeEncoder> enc(drmModeGetEncoder(fd,conn->encoder_id),drmModeFreeEncoder);
    if(!enc || enc->crtc_id!=crtc)return false;
    const auto& m=active->mode;
    if(!sm7750InitialTiming(profile.top.geometry,m.hdisplay,m.vdisplay,m.clock,m.htotal,m.vtotal,
            (m.flags&(DRM_MODE_FLAG_INTERLACE|DRM_MODE_FLAG_DBLSCAN))!=0,m.vscan))return false;
    Ptr<drmModePlaneRes,drmModeFreePlaneResources> planes(drmModeGetPlaneResources(fd),drmModeFreePlaneResources);
    if(!planes || planes->count_planes<1 || planes->count_planes>2)return false;
    std::vector<sm7750lease::Plane> list;
    for(uint32_t i=0;i<planes->count_planes;i++){
        Ptr<drmModePlane,drmModeFreePlane> plane(drmModeGetPlane(fd,planes->planes[i]),drmModeFreePlane);
        uint32_t type=0;
        if(!plane || !planeType(fd,plane->plane_id,type))return false;
        // The lessee resource list has exactly one CRTC, so bit zero is its index.
        list.push_back({plane->plane_id,type,plane->crtc_id,plane->fb_id,!!(plane->possible_crtcs&1)});
    }
    return sm7750lease::exactRoster({roster->objects,roster->objects+roster->count},cid,crtc,list);
}
}
int main(int argc,char** argv) {
    if(argc!=2 || !argv[1][0])return 69;
    for(const char* p=argv[1];*p;p++)if(*p<'0'||*p>'9')return 69;
    if(strlen(argv[1])>8 || argv[1][0]=='0') return 69;
    const int fd=atoi(argv[1]);if(fd<3)return 69;
    const auto policy=installedRetroidDisplayPolicy();
    if(!policy.ownerTest || !policy.profile || !policy.profile->sm7750 || !rootReadonly())return 69;
    // Read-only observation; successful return is not an admission receipt.
    if(!check(fd,*policy.profile))return 69;
    puts("SM7750 exact upper lease readback PASS");
    return 0;
}

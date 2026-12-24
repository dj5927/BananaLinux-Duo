/* SPDX-License-Identifier: GPL-3.0-or-later */
/* Candidate only. Never acquires a global DRM primary. */
#ifndef BANANA_LITE_VK_LEASE
#define BANANA_LITE_VK_LEASE
#include <xf86drm.h>
#include <xf86drmMode.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <stdio.h>
#include <errno.h>
typedef VkResult (VKAPI_PTR *banana_get_display_t)(VkPhysicalDevice,int32_t,uint32_t,VkDisplayKHR*);
typedef VkResult (VKAPI_PTR *banana_acquire_display_t)(VkPhysicalDevice,int32_t,VkDisplayKHR);

static int banana_lite_vk_pin(void)
{
    const char expected[]="duolite-vulkan-drmsingle-v1\n";
    char bytes[sizeof(expected)];
    struct stat st;
    int fd=open("/etc/banana/duolite-ra-vulkan-qualified",O_RDONLY|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK);
    if(fd<0) return 0;
    int ok=fstat(fd,&st)==0 && S_ISREG(st.st_mode) && st.st_uid==0 && !(st.st_mode&022) &&
           st.st_size==sizeof(expected)-1 && read(fd,bytes,sizeof bytes)==sizeof(expected)-1 &&
           !memcmp(bytes,expected,sizeof(expected)-1);
    close(fd);
    return ok;
}
static int banana_lite_vk_lease(int fd,uint32_t *connector)
{
    drmModeResPtr res=drmModeGetResources(fd);
    drmModeObjectListPtr grant=NULL;
    drmModeConnectorPtr conn=NULL;
    drmModeCrtcPtr crtc=NULL;
    int ret=0;
    if(!res || res->count_connectors!=1 || res->count_crtcs!=1 || !res->connectors || !res->crtcs) goto end;
    grant=drmModeGetLease(fd);
    if(!grant || (grant->count!=3 && grant->count!=4)) goto end;
    int found_c=0,found_r=0;
    for(unsigned i=0;i<grant->count;i++){
        if(grant->objects[i]==res->connectors[0]) found_c++;
        if(grant->objects[i]==res->crtcs[0]) found_r++;
    }
    if(found_c!=1 || found_r!=1) goto end;
    conn=drmModeGetConnectorCurrent(fd,res->connectors[0]);
    crtc=drmModeGetCrtc(fd,res->crtcs[0]);
    if(!conn || !crtc || conn->connector_type!=DRM_MODE_CONNECTOR_DSI ||
       conn->connector_type_id!=1 || conn->connection!=DRM_MODE_CONNECTED ||
       !crtc->mode_valid || crtc->mode.hdisplay!=1080 || crtc->mode.vdisplay!=1920 ||
       (crtc->mode.flags&(DRM_MODE_FLAG_INTERLACE|DRM_MODE_FLAG_DBLSCAN)) ||
       crtc->mode.vscan>1 || crtc->mode.htotal<1080 || crtc->mode.vtotal<1920 ||
       (uint64_t)crtc->mode.clock*1000000 < (uint64_t)59500*crtc->mode.htotal*crtc->mode.vtotal ||
       (uint64_t)crtc->mode.clock*1000000 > (uint64_t)60500*crtc->mode.htotal*crtc->mode.vtotal ||
       drmIsMaster(fd)!=1) goto end;
    *connector=res->connectors[0]; ret=1;
end:
    if(crtc) drmModeFreeCrtc(crtc);
    if(conn) drmModeFreeConnector(conn);
    if(grant) drmFree(grant);
    if(res) drmModeFreeResources(res);
    return ret;
}
static int banana_lite_vk_preinit(void)
{
    const char *v=getenv("BANANA_DRM_LEASE_FD");
    if(!v || !*v || !banana_lite_vk_pin() || strspn(v,"0123456789")!=strlen(v)) return 0;
    char *end; errno=0; long fd=strtol(v,&end,10);
    uint32_t connector;
    return !errno && !*end && fd>=3 && fd<=0x7fffffffL &&
           banana_lite_vk_lease((int)fd,&connector);
}
static VkDisplayKHR banana_lite_vk_display(VkInstance instance,VkPhysicalDevice phys,PFN_vkGetInstanceProcAddr proc)
{
    const char *v=getenv("BANANA_DRM_LEASE_FD");
    if(!v || !*v || !banana_lite_vk_pin() || strspn(v,"0123456789")!=strlen(v)) return VK_NULL_HANDLE;
    char *end; errno=0; long fd=strtol(v,&end,10);
    if(errno || *end || fd<3 || fd>0x7fffffffL) return VK_NULL_HANDLE;
    int copy=fcntl((int)fd,F_DUPFD_CLOEXEC,3);
    if(copy<0) return VK_NULL_HANDLE;
    uint32_t conn;
    VkDisplayKHR disp=VK_NULL_HANDLE;
    banana_get_display_t get=(banana_get_display_t)proc(instance,"vkGetDrmDisplayEXT");
    banana_acquire_display_t acquire=(banana_acquire_display_t)proc(instance,"vkAcquireDrmDisplayEXT");
    if(!get || !acquire || !banana_lite_vk_lease(copy,&conn) ||
       get(phys,copy,conn,&disp)!=VK_SUCCESS || disp==VK_NULL_HANDLE ||
       acquire(phys,copy,disp)!=VK_SUCCESS) { close(copy); return VK_NULL_HANDLE; }
    /* With the pinned Mesa implementation the acquired display fd is
     * retained and closed by wsi_display_release_display/finish. */
    return disp;
}
#endif

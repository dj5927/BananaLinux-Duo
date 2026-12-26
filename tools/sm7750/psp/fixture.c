#include <assert.h>
#include <stdbool.h>
#include <string.h>
#include <stdlib.h>
#include <stdio.h>
#include <stdint.h>
#include <sys/stat.h>
#include <xf86drmMode.h>
#define SDL_zero(x) memset(&(x),0,sizeof(x))
#define SDL_arraysize(x) (sizeof(x)/sizeof(*(x)))
#define SDL_getenv getenv
#define SDL_strcmp strcmp
#define SDL_strtol strtol
static uint32_t ids[]={10,20,30};
static drmModeRes mock_res={.count_connectors=1,.connectors=ids,.count_crtcs=1,.crtcs=ids+1};
static drmModeModeInfo mode={.hdisplay=1080,.vdisplay=1920};
static drmModeConnector mock_conn={.connector_type=DRM_MODE_CONNECTOR_DSI,.connector_type_id=1,
    .connection=DRM_MODE_CONNECTED,.count_modes=1,.modes=&mode,.encoder_id=40};
static drmModeEncoder mock_enc={.crtc_id=20};
static drmModeCrtc mock_active={.mode_valid=1};
static int fault;
static int fake(int fd,unsigned long cmd,struct drm_mode_get_lease *req){
    assert(fd==3 && cmd==DRM_IOCTL_MODE_GET_LEASE);
    req->count_objects=3;
    if(req->objects_ptr){
        uint32_t *dst=(void *)(uintptr_t)req->objects_ptr;
        memcpy(dst,ids,sizeof(ids));
        if(fault==1)dst[0]=99;
        if(fault==2)dst[1]=99;
        if(fault==3)req->count_objects=2;
    } else if(fault==4)req->count_objects=17;
    return fault==5 ? -1 : 0;
}
#define ioctl fake
#define KMSDRM_drmModeGetResources(fd) (&mock_res)
#define KMSDRM_drmModeGetConnector(fd,id) (&mock_conn)
#define KMSDRM_drmModeGetEncoder(fd,id) (&mock_enc)
#define KMSDRM_drmModeGetCrtc(fd,id) (&mock_active)
#define KMSDRM_drmModeFreeConnector(x) ((void)0)
#define KMSDRM_drmModeFreeEncoder(x) ((void)0)
#define KMSDRM_drmModeFreeCrtc(x) ((void)0)
#define KMSDRM_drmModeFreeResources(x) ((void)0)
#include "lease.inc"
#define BAD(field,value) do { __typeof__(field) saved=field; field=value; \
    assert(!BananaOwnerLeaseValid(3)); field=saved; } while(0)
int main(void){
    mock_active.mode=mode;
    assert(BananaOwnerLeaseRequested());
    assert(BananaOwnerLeaseValid(3));
    for(fault=1;fault<=5;fault++)assert(!BananaOwnerLeaseValid(3));
    fault=0;
    BAD(mock_res.count_connectors,2);
    BAD(mock_res.count_crtcs,2);
    BAD(mock_conn.connector_type_id,2);
    BAD(mock_conn.connection,DRM_MODE_DISCONNECTED);
    BAD(mock_conn.count_modes,0);
    BAD(mock_enc.crtc_id,22);
    BAD(mock_active.mode_valid,0);
    BAD(mock_active.mode.hdisplay,1920);
    BAD(mock_active.mode.vdisplay,1080);
    assert(BananaOwnerLeaseFd()==3);
    setenv("BANANA_BOTTOM","DSI-1",1);
    assert(BananaOwnerLeaseFd()==-1);
    setenv("BANANA_BOTTOM","DSI-2",1);
    setenv("BANANA_BOARD","retroid-duo-lite-plus",1);
    assert(BananaOwnerLeaseFd()==-1);
    setenv("BANANA_SM7750_SA_TOP_LEASE","retroid-duo-lite-plus",1);
    assert(BananaOwnerLeaseFd()==3);
    setenv("BANANA_OWNER_GPU_SA_LEASE","duolite-gles-v1",1);
    assert(BananaOwnerLeaseFd()==-1);
    puts("PASS mock lease");
}

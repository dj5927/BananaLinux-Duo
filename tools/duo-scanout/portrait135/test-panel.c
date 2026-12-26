/* SPDX-License-Identifier: MIT */
/* Synthetic SDL and DRM edges. No hardware or real file descriptors. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include "SDL_bananaownerflip.h"
#include <drm/drm_mode.h>
#include "portrait.h"
typedef uint64_t Uint64;
typedef struct {
    unsigned conn,crtc,w,h;
    struct {unsigned handle,fb,pitch; Uint64 size; void *map;} buf[2];
    int front;
} BP_Panel;
static BP_Panel bp_p[1];
static int bp_on=1,bp_single=1,bp_rotation=270,bp_compact,bp_volume_enabled,bp_fd=7;
static struct banana_test_flip bp_exact_test;
static struct portrait bp_gpu;
static int bp_gpu_disabled;
static int test_source,test_version,enabled,owner,exported,failed_export,closed,imported,drawn,submitted,ack,submit,draw;
#define SDL_zero(x) memset(&(x),0,sizeof(x))
#define SDL_strcmp strcmp
#define SDL_SetError(x) (-1)
#define SDL_GetPerformanceCounter() ((Uint64)1)
#define SDL_GetPerformanceFrequency() ((Uint64)1000)
#define bp_test_mode() 1
#define bp_flycast_test() 1
#define bp_single_pixels(...) assert(0)
#define eglGetCurrentContext() 1
#define eglGetCurrentDisplay() 1
#define eglQueryContext(a,b,c,d) ((*(d)=test_version),1)
#define glGetIntegerv(a,b) (*(b)=test_source)
#define current(p) 1
#define close mock_close
static int mock_close(int fd){assert(fd==31 || fd==32);closed++;return 0;}
#define bp_test_ack(t,c) (ack)
#define ioctl fake_flip
static const char *SDL_getenv(const char *name){
    if(!strcmp(name,PORTRAIT_OWNER))return owner?"1":NULL;
    if(!strcmp(name,"BANANA_PORTRAIT135"))return enabled?"1":NULL;
    return NULL;
}
static int bp_ioctl(unsigned long op,struct drm_prime_handle *ph){
    assert(op==DRM_IOCTL_PRIME_HANDLE_TO_FD && ph->flags==(DRM_CLOEXEC|DRM_RDWR));
    assert(ph->handle==11U+(unsigned)exported);
    if(++exported==failed_export)return -1;
    ph->fd=30+exported;return 0;
}
static int fake_flip(int fd,unsigned long op,struct drm_mode_crtc_page_flip *pf){
    assert(fd==7 && op==DRM_IOCTL_MODE_PAGE_FLIP && pf->crtc_id==41);
    assert(pf->fb_id==bp_p[0].buf[bp_p[0].front^1].fb);
    assert(pf->user_data==bp_exact_test.token && pf->flags==DRM_MODE_PAGE_FLIP_EVENT);
    submitted++;return submit?0:-1;
}
int portrait_draw(struct portrait *p,unsigned back){
    assert(p->render && back==(unsigned)(bp_p[0].front^1));
    drawn++;return draw;
}
int portrait_open(struct portrait *p,const int fd[2],const int stride[2]){
    assert(fd[0]==31 && fd[1]==32 && stride[0]==4352 && stride[1]==4352);
    p->width=960;p->height=540;p->render=(EGLContext)(uintptr_t)(imported==1);
    return imported;
}
int portrait_close(struct portrait *p){SDL_zero(*p);return 0;}
#include "present.inc"
static void reset(void){
    SDL_zero(bp_exact_test);SDL_zero(bp_gpu);SDL_zero(bp_p);
    bp_p[0].crtc=41;bp_p[0].w=1080;bp_p[0].h=1920;
    for(int i=0;i<2;i++){
        bp_p[0].buf[i].handle=11+i;bp_p[0].buf[i].fb=20+i;
        bp_p[0].buf[i].map=bp_p;bp_p[0].buf[i].pitch=4352;
        bp_p[0].buf[i].size=4352*1920;
    }
    bp_gpu_disabled=test_source=exported=failed_export=closed=drawn=submitted=0;
    test_version=3;owner=enabled=imported=ack=submit=draw=1;
}
#define frame() BP_PortraitFrame(960,540)
int main(void){
    reset();enabled=0;assert(!frame());enabled=1;owner=0;assert(!frame());
    owner=1;test_source=1;assert(!frame());test_source=0;test_version=2;assert(!frame());
    test_version=3;bp_rotation=90;assert(!frame());bp_rotation=270;
    assert(!BP_PortraitFrame(640,480) && !exported);
    for(int i=1;i<=2;i++){
        reset();failed_export=i;assert(!frame() && !frame() && closed==i-1 && exported==i);
    }
    reset();imported=0;assert(!frame() && !frame() && closed==2 && !drawn);
    reset();assert(frame()==1 && frame()==1 && frame()==1);
    assert(exported==2 && closed==2 && bp_p[0].front==1 && drawn==3 && submitted==3);
    for(int i=0;i<4;i++){
        reset();
        if(i==0)imported=-1;
        if(i==1)draw=0;
        if(i==2)submit=0;
        if(i==3)ack=0;
        assert(frame()==-1 && frame()==-1);
        assert(bp_exact_test.failed && !bp_p[0].front && submitted==(i>=2) && drawn==(i>=1));
    }
    puts("PASS route, fallback, cleanup, back buffer ownership, flip and acknowledgement failures");
}

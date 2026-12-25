/* Test executable only. All display operations target a temporary memory file. */
#define _GNU_SOURCE
#include <assert.h>
#include <fcntl.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#include <drm/drm.h>
#include <drm/drm_mode.h>
#include "SDL.h"

static int source, scenario, shown, allocated, buffers;
static const unsigned bytes = 1080 * 1920 * 4;

int ioctl(int fd, unsigned long req, ...) {
    struct stat a,b;
    if (fstat(fd,&a) || fstat(source,&b) || a.st_dev!=b.st_dev || a.st_ino!=b.st_ino)
        return -1;
    va_list ap;
    va_start(ap, req);
    void *arg = va_arg(ap, void *);
    va_end(ap);
    switch (req) {
    case DRM_IOCTL_MODE_GETRESOURCES: {
        struct drm_mode_card_res *r=arg;
        if (r->connector_id_ptr) *(uint32_t *)(uintptr_t)r->connector_id_ptr=11;
        r->count_connectors=scenario==1?2:1;
        break;
    }
    case DRM_IOCTL_MODE_GETCONNECTOR: {
        struct drm_mode_get_connector *c=arg;
        assert(c->connector_id==11);
        c->connection=1; c->encoder_id=12;
        c->connector_type=DRM_MODE_CONNECTOR_DSI;
        c->connector_type_id=scenario==2?2:1;
        break;
    }
    case DRM_IOCTL_MODE_GETENCODER:
        ((struct drm_mode_get_encoder *)arg)->crtc_id=13;
        break;
    case DRM_IOCTL_MODE_GETCRTC: {
        struct drm_mode_crtc *cr=arg;
        cr->mode_valid=1; cr->mode.hdisplay=scenario==3?1280:1080;
        cr->mode.vdisplay=1920;
        break;
    }
    case DRM_IOCTL_MODE_GET_LEASE: {
        struct drm_mode_get_lease *l=arg;
        uint32_t *v=(uint32_t *)(uintptr_t)l->objects_ptr;
        assert(l->count_objects==4);
        v[0]=11; v[1]=scenario==4?17:13; v[2]=14; v[3]=15;
        l->count_objects=scenario==5?2:scenario==7?4:3;
        break;
    }
    case DRM_IOCTL_MODE_GETPLANE: {
        struct drm_mode_get_plane *p=arg;
        if (p->plane_id!=14 && p->plane_id!=15) return -1;
        p->crtc_id=scenario==6?16:13;
        break;
    }
    case DRM_IOCTL_MODE_CREATE_DUMB: {
        struct drm_mode_create_dumb *d=arg;
        assert(d->width==1080 && d->height==1920 && d->bpp==32);
        d->handle=++allocated; d->size=bytes; d->pitch=4320;
        buffers++;
        break;
    }
    case DRM_IOCTL_MODE_ADDFB: {
        struct drm_mode_fb_cmd *f=arg;
        f->fb_id=20+f->handle;
        break;
    }
    case DRM_IOCTL_MODE_MAP_DUMB: {
        struct drm_mode_map_dumb *m=arg;
        m->offset=(m->handle-1)*bytes;
        break;
    }
    case DRM_IOCTL_MODE_SETCRTC: {
        struct drm_mode_crtc *s=arg;
        assert(s->count_connectors==1 && s->crtc_id==13);
        assert(*(uint32_t *)(uintptr_t)s->set_connectors_ptr==11);
        shown++;
        break;
    }
    case DRM_IOCTL_MODE_RMFB: break;
    case DRM_IOCTL_MODE_DESTROY_DUMB: buffers--; break;
    default: return -1;
    }
    return 0;
}

int main(void) {
    char value[32];
    source=memfd_create("panel-test",MFD_CLOEXEC);
    assert(source>=3 && !ftruncate(source,2*bytes));
    snprintf(value,sizeof value,"%d",source);
    setenv("BANANA_DRM_LEASE_FD",value,1);
    for(int i=0;i<=8;i++) {
        scenario=i; allocated=shown=0;
        int result=SDL_Init(SDL_INIT_VIDEO);
        if (i==0 || i>=7) {
            SDL_DisplayMode mode;
            if(result) { puts(SDL_GetError()); return 1; }
            assert(SDL_GetNumVideoDisplays()==1 && !SDL_GetCurrentDisplayMode(0,&mode));
            assert(mode.w==1920 && mode.h==1080 && shown==1 && allocated==2);
        } else assert(result<0 && shown==0 && allocated==0);
        SDL_Quit();
        assert(buffers==0 && fcntl(source,F_GETFD)>=0);
    }
    close(source);
    puts("PASS simulated top panel, six rejected layouts, overlay and reopen");
}

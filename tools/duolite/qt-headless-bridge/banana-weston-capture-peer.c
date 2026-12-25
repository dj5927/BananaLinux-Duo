/* SPDX-License-Identifier: MIT */
#define _GNU_SOURCE
#include "bridge-wire.h"
#include <poll.h>
#include <stdio.h>
#include <time.h>
#include <wayland-client.h>
/* Generated at build time from pinned Weston14.0.2 protocol XML. */
#include "weston-output-capture-client-protocol.h"

struct peer {
    struct wl_display *display;
    struct wl_registry *registry;
    struct wl_shm *shm;
    struct wl_output *output;
    struct weston_capture_v1 *factory;
    struct weston_capture_source_v1 *source;
    struct wl_shm_pool *pool;
    struct wl_buffer *buffer;
    struct bq_geometry g;
    struct bq_peer parent;
    struct stat buffer_id;
    uint8_t generation[16];
    uint64_t seq;
    uint32_t out_global,shm_global,factory_global;
    int ctl,frame;
    bool bad,stopping,ready,shm_xrgb,output_mode,format,size,sync_done,outstanding,complete;
};

static int64_t now_ms(void)
{
    struct timespec t;
    if(clock_gettime(CLOCK_MONOTONIC,&t))return -1;
    return (int64_t)t.tv_sec*1000+t.tv_nsec/1000000;
}

static bool stable_memfd(struct peer *p)
{
    struct stat st;
    return bq_memfd_ok(p->frame,&p->g)&&!fstat(p->frame,&st)&&
           st.st_dev==p->buffer_id.st_dev&&st.st_ino==p->buffer_id.st_ino;
}

static void shm_format(void *data,struct wl_shm *shm,uint32_t fmt)
{
    (void)shm;struct peer *p=data;if(fmt==WL_SHM_FORMAT_XRGB8888)p->shm_xrgb=true;
}
static const struct wl_shm_listener shm_listener={.format=shm_format};

static void out_geometry(void *data,struct wl_output *out,int32_t x,int32_t y,int32_t pw,int32_t ph,
                         int32_t sub,const char *make,const char *model,int32_t transform)
{
    (void)out;(void)pw;(void)ph;(void)sub;(void)make;(void)model;
    struct peer *p=data;if(x||y||transform!=WL_OUTPUT_TRANSFORM_NORMAL)p->bad=true;
}
static void out_mode(void *data,struct wl_output *out,uint32_t flags,int32_t w,int32_t h,int32_t refresh)
{
    (void)out;(void)refresh;struct peer *p=data;
    if(flags&WL_OUTPUT_MODE_CURRENT){
        if(w!=(int32_t)p->g.width||h!=(int32_t)p->g.height)p->bad=true;
        else p->output_mode=true;
    }
}
/* Bind version1: geometry/mode only, no unexpected higher-version events. */
static const struct wl_output_listener output_listener={.geometry=out_geometry,.mode=out_mode};

static void global(void *data,struct wl_registry *reg,uint32_t name,const char *iface,uint32_t version)
{
    struct peer *p=data;
    if(!strcmp(iface,"wl_shm")){
        if(p->shm||version<1){p->bad=true;return;}
        p->shm=wl_registry_bind(reg,name,&wl_shm_interface,1);p->shm_global=name;
        if(!p->shm||wl_shm_add_listener(p->shm,&shm_listener,p)<0)p->bad=true;
    }else if(!strcmp(iface,"wl_output")){
        if(p->output||version<1){p->bad=true;return;}
        p->output=wl_registry_bind(reg,name,&wl_output_interface,1);p->out_global=name;
        if(!p->output||wl_output_add_listener(p->output,&output_listener,p)<0)p->bad=true;
    }else if(!strcmp(iface,"weston_capture_v1")){
        if(p->factory||version<1){p->bad=true;return;}
        p->factory=wl_registry_bind(reg,name,&weston_capture_v1_interface,1);p->factory_global=name;
        if(!p->factory)p->bad=true;
    }
}
static void global_remove(void *data,struct wl_registry *reg,uint32_t name)
{
    (void)reg;struct peer *p=data;
    if(name==p->out_global||name==p->shm_global||name==p->factory_global)p->bad=true;
}
static const struct wl_registry_listener registry_listener={global,global_remove};

static void format(void *data,struct weston_capture_source_v1 *src,uint32_t fourcc)
{
    (void)src;struct peer *p=data;
    if(fourcc!=BQ_XRGB8888||p->ready)p->bad=true;else p->format=true;
}
static void size(void *data,struct weston_capture_source_v1 *src,int32_t w,int32_t h)
{
    (void)src;struct peer *p=data;
    if(w!=(int32_t)p->g.width||h!=(int32_t)p->g.height||p->ready)p->bad=true;else p->size=true;
}
static void complete(void *data,struct weston_capture_source_v1 *src)
{
    (void)src;struct peer *p=data;
    if(!p->outstanding||p->complete)p->bad=true;else p->complete=true;
}
static void retry(void *data,struct weston_capture_source_v1 *src)
{
    (void)src;((struct peer*)data)->bad=true;
}
static void failed(void *data,struct weston_capture_source_v1 *src,const char *message)
{
    (void)src;(void)message;((struct peer*)data)->bad=true;
}
static const struct weston_capture_source_v1_listener source_listener={
    .format=format,.size=size,.complete=complete,.retry=retry,.failed=failed};

static void synced(void *data,struct wl_callback *cb,uint32_t serial)
{
    (void)serial;struct peer *p=data;p->sync_done=true;wl_callback_destroy(cb);
}
static const struct wl_callback_listener sync_listener={.done=synced};

/* A bounded Wayland pump, with parent control prioritized over compositor
 * traffic. Never use an unbounded wl_display_roundtrip or fallback socket. */
static int pump(struct peer *p,int64_t deadline)
{
    struct pollfd first={p->ctl,POLLIN,0};
    if(poll(&first,1,0)>0&&first.revents&POLLIN)return 2;
    if(p->bad)return -1;
    while(wl_display_prepare_read(p->display)!=0){
        if(wl_display_dispatch_pending(p->display)<0||p->bad)return -1;
        /* Return to caller so completion/sync conditions are observed
         * before blocking again. */
        return 1;
    }
    short events=POLLIN;
    if(wl_display_flush(p->display)<0){
        if(errno!=EAGAIN){wl_display_cancel_read(p->display);return -1;}
        events|=POLLOUT;
    }
    int64_t now=now_ms(),remaining=deadline-now;
    if(now<0||remaining<=0){wl_display_cancel_read(p->display);return -1;}
    struct pollfd fds[2]={{wl_display_get_fd(p->display),events,0},{p->ctl,POLLIN,0}};
    int n=poll(fds,2,remaining>1000?1000:(int)remaining);
    if(n<0&&errno==EINTR){wl_display_cancel_read(p->display);return 1;}
    if(n<0){wl_display_cancel_read(p->display);return -1;}
    if(fds[1].revents&POLLIN){wl_display_cancel_read(p->display);return 2;}
    if(fds[1].revents&(POLLERR|POLLHUP|POLLNVAL)){wl_display_cancel_read(p->display);return -1;}
    if(fds[0].revents&(POLLERR|POLLHUP|POLLNVAL)){wl_display_cancel_read(p->display);return -1;}
    if(fds[0].revents&POLLIN){
        if(wl_display_read_events(p->display)<0)return -1;
    }else wl_display_cancel_read(p->display);
    if(fds[0].revents&POLLOUT&&wl_display_flush(p->display)<0&&errno!=EAGAIN)return -1;
    if(wl_display_dispatch_pending(p->display)<0||p->bad)return -1;
    return 1;
}

/* Parent can stop during handshake/capture; another capture while pending
 * is refused. Sequence is exact across this dedicated frame channel. */
static int command(struct peer *p,bool allow_capture)
{
    uint8_t raw[BQ_CONTROL_BYTES];struct bq_control c;
    int r=bq_receive(p->ctl,raw,sizeof raw,&p->parent);
    if(r<=0)return r;
    if(!bq_ctl_decode(raw,p->generation,p->seq,&c)||c.a||c.b)return -1;
    if(c.kind==BQ_STOP){p->seq=c.seq;p->stopping=true;return 1;}
    if(c.kind!=BQ_CAPTURE||!allow_capture||!p->ready||p->outstanding||!stable_memfd(p))return -1;
    p->seq=c.seq;p->outstanding=true;p->complete=false;
    weston_capture_source_v1_capture(p->source,p->buffer);
    return 1;
}

static int wait_until(struct peer *p,const bool *done,int timeout_ms)
{
    int64_t start=now_ms();if(start<0)return -1;
    while(!*done&&!p->bad&&!p->stopping){
        int r=pump(p,start+timeout_ms);
        if(r<0)return -1;
        if(r==2&&command(p,false)<0)return -1;
    }
    return p->bad&&!p->stopping?-1:0;
}

static int sync_wait(struct peer *p)
{
    p->sync_done=false;
    struct wl_callback *cb=wl_display_sync(p->display);
    if(!cb||wl_callback_add_listener(cb,&sync_listener,p)<0)return -1;
    return wait_until(p,&p->sync_done,3000);
}

static bool status(struct peer *p,uint8_t kind)
{
    uint8_t raw[BQ_FRAME_BYTES];bq_frame_encode(raw,p->generation,kind,p->seq,&p->g);
    return bq_send(p->ctl,raw,sizeof raw);
}

static int initialize(struct peer *p)
{
    p->registry=wl_display_get_registry(p->display);
    if(!p->registry||wl_registry_add_listener(p->registry,&registry_listener,p)<0||sync_wait(p)<0)return -1;
    if(p->stopping)return 0;
    if(!p->shm||!p->output||!p->factory)return -1;
    p->source=weston_capture_v1_create(p->factory,p->output,WESTON_CAPTURE_V1_SOURCE_FRAMEBUFFER);
    if(!p->source||weston_capture_source_v1_add_listener(p->source,&source_listener,p)<0||sync_wait(p)<0)return -1;
    if(p->stopping)return 0;
    if(!p->shm_xrgb||!p->output_mode||!p->format||!p->size||!stable_memfd(p))return -1;
    p->pool=wl_shm_create_pool(p->shm,p->frame,(int32_t)p->g.bytes);
    if(!p->pool)return -1;
    p->buffer=wl_shm_pool_create_buffer(p->pool,0,(int32_t)p->g.width,(int32_t)p->g.height,(int32_t)p->g.stride,WL_SHM_FORMAT_XRGB8888);
    if(!p->buffer||sync_wait(p)<0)return -1;
    if(p->stopping)return 0;
    p->ready=true;
    return status(p,BQ_SESSION_READY)?0:-1; /* seq0, no pixels */
}

int main(int argc,char **argv)
{
    (void)argv;
    struct peer p={.ctl=-1,.frame=-1};int wayland=-1;uint32_t w,h;
    int rc=EXIT_FAILURE;
    if(argc!=1||!bq_parent_env(&p.parent)||!bq_generation_env(p.generation)||
       !bq_uint_env("BANANA_QT_WIDTH",1,2048,&w)||!bq_uint_env("BANANA_QT_HEIGHT",1,2048,&h)||
       !bq_geometry_init(&p.g,w,h)||!bq_fd_env("BANANA_QT_CAPTURE_FD",&wayland)||
       !bq_fd_env("BANANA_QT_FRAME_CONTROL_FD",&p.ctl)||!bq_fd_env("BANANA_QT_FRAME_FD",&p.frame)||
       wayland==p.ctl||wayland==p.frame||p.ctl==p.frame||
       !bq_unix_fd(wayland,SOCK_STREAM)||!bq_unix_fd(p.ctl,SOCK_SEQPACKET)||!bq_passcred(p.ctl)||
       !bq_memfd_ok(p.frame,&p.g)||fstat(p.frame,&p.buffer_id)||
       getenv("DISPLAY")||getenv("WAYLAND_DISPLAY")||getenv("WAYLAND_SOCKET"))
        goto out;
    int flags=fcntl(p.frame,F_GETFD);
    if(flags<0||fcntl(p.frame,F_SETFD,flags|FD_CLOEXEC)<0)goto out;
    p.display=wl_display_connect_to_fd(wayland);
    wayland=-1; /* libwayland owns the passed FD */
    if(!p.display||initialize(&p)<0)goto out;
    while(!p.stopping&&!p.bad){
        int64_t start=now_ms();if(start<0)goto out;
        while(!p.outstanding&&!p.stopping&&!p.bad){
            int r=pump(&p,start+10000);
            if(r<0||(r==2&&command(&p,true)<0))goto out;
        }
        if(p.stopping)break;
        if(wait_until(&p,&p.complete,2000)<0)goto out;
        if(p.stopping)break;
        if(!p.complete||!stable_memfd(&p)||!status(&p,BQ_FRAME_READY))goto out;
        p.outstanding=false;p.complete=false;
    }
    if(!p.stopping)goto out;
    /* Disconnect the exact capture client before reporting STOPPED. Parent
     * still must wait for the supervised compositor and menu return. */
    if(p.source){weston_capture_source_v1_destroy(p.source);p.source=NULL;(void)wl_display_flush(p.display);}
    wl_display_disconnect(p.display);p.display=NULL;
    if(status(&p,BQ_STOPPED))rc=EXIT_SUCCESS;
out:
    if(p.display)wl_display_disconnect(p.display);
    if(wayland==p.frame)p.frame=-1;
    if(wayland==p.ctl)p.ctl=-1;
    if(p.frame==p.ctl)p.ctl=-1;
    if(wayland>=0)close(wayland);
    if(p.frame>=0)close(p.frame);
    if(p.ctl>=0)close(p.ctl);
    return rc;
}


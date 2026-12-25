/* SPDX-License-Identifier: MIT */
/* Source candidate for exact Weston 14.0.2 only. No DRM, seatd or evdev access. */
#define _GNU_SOURCE
#include "bridge-wire.h"
#include <linux/input-event-codes.h>
#include <time.h>
#include <wayland-server-core.h>
#include <libweston/libweston.h>
/* Exact pinned archive private declarations, not an assumed stable ABI. */
#include "libweston/libweston-internal.h"
#include "libweston/backend.h"

struct bridge {
    struct weston_compositor *ec;
    struct weston_output *output;
    struct wl_client *capture;
    struct weston_seat seat;
    struct wl_listener authority, capture_destroy, output_destroy, compositor_destroy;
    struct wl_event_source *control_event,*stop_timer;
    struct bq_geometry geometry;
    struct bq_peer parent;
    uint8_t generation[16];
    uint64_t seq;
    int control_fd;
    uint16_t keys;
    bool button,seat_initialized,authority_linked,capture_linked,output_linked,compositor_linked;
    bool stopping,failed;
};

static bool exact_output(const struct bridge *b)
{
    const struct weston_output *o=b->output;
    return o&&o->enabled&&o->name&&!strcmp(o->name,"headless")&&o->current_mode&&
        o->current_mode->width==(int32_t)b->geometry.width&&o->current_mode->height==(int32_t)b->geometry.height&&
        o->width==(int32_t)b->geometry.width&&o->height==(int32_t)b->geometry.height&&
        o->current_scale==1&&o->transform==WL_OUTPUT_TRANSFORM_NORMAL&&o->pos.c.x==0&&o->pos.c.y==0&&
        wl_list_length(&b->ec->output_list)==1&&!b->ec->multi_backend&&b->ec->renderer&&
        b->ec->renderer->type==WESTON_RENDERER_PIXMAN;
}

static void auth(struct wl_listener *listener,struct weston_output_capture_attempt *attempt)
{
    struct bridge *b=wl_container_of(listener,b,authority);
    if(!b->stopping&&!b->failed&&exact_output(b)&&attempt->who&&
       attempt->who->client==b->capture&&attempt->who->output==b->output)
        attempt->authorized=true;
    else attempt->denied=true;
}

static uint32_t kernel_key(uint32_t which)
{
    switch(which){
        case BQ_KEY_UP:return KEY_UP;
        case BQ_KEY_DOWN:return KEY_DOWN;
        case BQ_KEY_LEFT:return KEY_LEFT;
        case BQ_KEY_RIGHT:return KEY_RIGHT;
        case BQ_KEY_CONFIRM:return KEY_ENTER;
        case BQ_KEY_CANCEL:return KEY_ESC;
        case BQ_KEY_TAB:return KEY_TAB;
        case BQ_KEY_BACKTAB:return KEY_TAB;
        default:return 0;
    }
}

static bool send_key(struct bridge *b,uint32_t which,bool down,const struct timespec *t)
{
    uint32_t code=kernel_key(which);
    if(!code||which>8)return false;
    uint16_t bit=(uint16_t)(1u<<(which-1u));
    if(!!(b->keys&bit)==down)return false;
    if((which==BQ_KEY_TAB||which==BQ_KEY_BACKTAB)&&down&&
       (b->keys&((1u<<(BQ_KEY_TAB-1u))|(1u<<(BQ_KEY_BACKTAB-1u)))))return false;
    if(which==BQ_KEY_BACKTAB&&down)
        notify_key(&b->seat,t,KEY_LEFTSHIFT,WL_KEYBOARD_KEY_STATE_PRESSED,STATE_UPDATE_AUTOMATIC);
    notify_key(&b->seat,t,code,down?WL_KEYBOARD_KEY_STATE_PRESSED:WL_KEYBOARD_KEY_STATE_RELEASED,STATE_UPDATE_AUTOMATIC);
    if(which==BQ_KEY_BACKTAB&&!down)
        notify_key(&b->seat,t,KEY_LEFTSHIFT,WL_KEYBOARD_KEY_STATE_RELEASED,STATE_UPDATE_AUTOMATIC);
    if(down)b->keys|=bit;else b->keys&=(uint16_t)~bit;
    return true;
}

static void release_inputs(struct bridge *b)
{
    struct timespec t;
    if(!b->seat_initialized||clock_gettime(CLOCK_MONOTONIC,&t))return;
    for(uint32_t k=1;k<=8;k++)
        if(b->keys&(1u<<(k-1u)))(void)send_key(b,k,false,&t);
    if(b->button){
        notify_button(&b->seat,&t,BTN_LEFT,WL_POINTER_BUTTON_STATE_RELEASED);
        notify_pointer_frame(&b->seat);b->button=false;
    }
}

static void fail(struct bridge *b)
{
    if(b->failed)return;
    b->failed=true;release_inputs(b);
    weston_compositor_exit_with_code(b->ec,EXIT_FAILURE);
}

static int stop_timeout(void *data)
{
    struct bridge *b=data;
    fail(b);return 0;
}

static void on_capture_destroy(struct wl_listener *listener,void *data)
{
    (void)data;struct bridge *b=wl_container_of(listener,b,capture_destroy);
    wl_list_remove(&listener->link);b->capture_linked=false;b->capture=NULL;
    if(b->stopping&&!b->failed)weston_compositor_exit(b->ec);
    else fail(b);
}

static void on_output_destroy(struct wl_listener *listener,void *data)
{
    (void)data;struct bridge *b=wl_container_of(listener,b,output_destroy);
    wl_list_remove(&listener->link);b->output_linked=false;b->output=NULL;
    if(!b->stopping)fail(b);
}

static void cleanup(struct bridge *b)
{
    b->stopping=true;
    /* Normal/failure stop releases keys before exit. A compositor destroy
     * may already have removed the shell grabs; release the virtual seat
     * itself rather than send fresh input into a dying shell. */
    if(b->control_event)wl_event_source_remove(b->control_event);
    if(b->stop_timer)wl_event_source_remove(b->stop_timer);
    if(b->authority_linked)wl_list_remove(&b->authority.link);
    if(b->capture_linked)wl_list_remove(&b->capture_destroy.link);
    if(b->output_linked)wl_list_remove(&b->output_destroy.link);
    if(b->compositor_linked)wl_list_remove(&b->compositor_destroy.link);
    if(b->capture)wl_client_destroy(b->capture);
    if(b->seat_initialized)weston_seat_release(&b->seat);
    if(b->control_fd>=0)close(b->control_fd);
    free(b);
}

static void on_compositor_destroy(struct wl_listener *listener,void *data)
{
    (void)data;struct bridge *b=wl_container_of(listener,b,compositor_destroy);
    cleanup(b);
}

static int control(int fd,uint32_t mask,void *data)
{
    struct bridge *b=data;
    if(mask&(WL_EVENT_HANGUP|WL_EVENT_ERROR)){fail(b);return 0;}
    uint8_t raw[BQ_CONTROL_BYTES];struct bq_control c;struct timespec t;
    int r=bq_receive(fd,raw,sizeof raw,&b->parent);
    if(r==0)return 0;
    if(r<0||!bq_ctl_decode(raw,b->generation,b->seq,&c)||b->stopping||b->failed||
       !exact_output(b)||clock_gettime(CLOCK_MONOTONIC,&t)){fail(b);return 0;}
    b->seq=c.seq;
    switch(c.kind){
        case BQ_KEY:
            if(c.b>1||!send_key(b,c.a,c.b!=0,&t))fail(b);
            break;
        case BQ_POINT:{
            if(c.a>=b->geometry.width||c.b>=b->geometry.height){fail(b);break;}
            struct weston_coord_global p={.c={(double)c.a,(double)c.b}};
            notify_motion_absolute(&b->seat,&t,p);
            notify_pointer_frame(&b->seat);
            break;
        }
        case BQ_BUTTON:
            if(c.a!=BQ_BUTTON_LEFT||c.b>1||b->button==(c.b!=0)){fail(b);break;}
            b->button=c.b!=0;
            notify_button(&b->seat,&t,BTN_LEFT,b->button?WL_POINTER_BUTTON_STATE_PRESSED:WL_POINTER_BUTTON_STATE_RELEASED);
            notify_pointer_frame(&b->seat);break;
        case BQ_STOP:
            if(c.a||c.b){fail(b);break;}
            /* Revoke capture immediately, release only our virtual keys.
             * Parent then stops the capture peer; its disconnect gives
             * the compositor orderly exit. A missing peer is bounded. */
            b->stopping=true;release_inputs(b);
            if(!b->capture)weston_compositor_exit(b->ec);
            else if(wl_event_source_timer_update(b->stop_timer,2000)<0)fail(b);
            break;
        default:fail(b);break;
    }
    return 0;
}

/* Actual Weston14.0.2 frontend/main.c loads this symbol after the output and
 * kiosk shell. Supervisor passes only fixed inherited FDs; no app launch. */
WL_EXPORT int wet_module_init(struct weston_compositor *ec,int *argc,char *argv[]);
WL_EXPORT int wet_module_init(struct weston_compositor *ec,int *argc,char *argv[])
{
    (void)argc;(void)argv;
    struct bridge *b=calloc(1,sizeof *b);int auth_fd=-1;uint32_t w,h;
    if(!b)return -1;
    b->ec=ec;b->control_fd=-1;
    if(!bq_parent_env(&b->parent)||!bq_generation_env(b->generation)||
       !bq_uint_env("BANANA_QT_WIDTH",1,2048,&w)||!bq_uint_env("BANANA_QT_HEIGHT",1,2048,&h)||
       !bq_geometry_init(&b->geometry,w,h)||
       !bq_fd_env("BANANA_QT_AUTHORITY_FD",&auth_fd)||
       !bq_fd_env("BANANA_QT_INPUT_FD",&b->control_fd)||auth_fd==b->control_fd||
       !bq_unix_fd(auth_fd,SOCK_STREAM)||!bq_unix_fd(b->control_fd,SOCK_SEQPACKET)||
       !bq_passcred(b->control_fd)||!wl_list_empty(&ec->seat_list)||
       getenv("WAYLAND_SERVER_SOCKET")||getenv("WAYLAND_SOCKET")||getenv("DISPLAY"))
        goto refuse;
    /* Never accept a different virtual or hardware output. */
    b->output=weston_compositor_find_output_by_name(ec,"headless");
    if(!exact_output(b))goto refuse;
    b->capture=wl_client_create(ec->wl_display,auth_fd);
    if(!b->capture)goto refuse;
    auth_fd=-1; /* libwayland owns successful connection */
    b->capture_destroy.notify=on_capture_destroy;
    wl_client_add_destroy_listener(b->capture,&b->capture_destroy);b->capture_linked=true;
    b->output_destroy.notify=on_output_destroy;
    wl_signal_add(&b->output->destroy_signal,&b->output_destroy);b->output_linked=true;
    b->compositor_destroy.notify=on_compositor_destroy;
    wl_signal_add(&ec->destroy_signal,&b->compositor_destroy);b->compositor_linked=true;
    weston_compositor_add_screenshot_authority(ec,&b->authority,auth);b->authority_linked=true;
    weston_seat_init(&b->seat,ec,"banana-private-virtual");
    b->seat_initialized=true;
    if(weston_seat_init_keyboard(&b->seat,NULL)<0||weston_seat_init_pointer(&b->seat)<0)goto refuse;
    struct wl_event_loop *loop=wl_display_get_event_loop(ec->wl_display);
    b->control_event=wl_event_loop_add_fd(loop,b->control_fd,WL_EVENT_READABLE,control,b);
    b->stop_timer=wl_event_loop_add_timer(loop,stop_timeout,b);
    if(!b->control_event||!b->stop_timer)goto refuse;
    return 0;
refuse:
    if(auth_fd==b->control_fd)b->control_fd=-1;
    if(auth_fd>=0)close(auth_fd);
    cleanup(b);return -1;
}


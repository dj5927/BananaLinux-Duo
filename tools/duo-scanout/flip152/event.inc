#include "meter.h"
static int ack152(uint64_t token,uint32_t crtc){
    struct drm_event_vblank ev={0};
    uint64_t t=1000000+token*1000000/60;
    ev.base.type=DRM_EVENT_FLIP_COMPLETE;
    ev.base.length=sizeof ev;
    ev.user_data=token;
    ev.crtc_id=crtc;
    ev.tv_sec=t/1000000;
    ev.tv_usec=t%1000000;
    assert(!event152(&ev,sizeof ev,token+1,crtc));
    assert(!event152(&ev,sizeof ev,token,crtc+1));
    assert(!event152(&ev,sizeof ev-1,token,crtc));
    return ack && event152(&ev,sizeof ev,token,crtc);
}
#define bp_test_ack(t,c) ack152(t,c)

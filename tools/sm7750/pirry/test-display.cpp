#include "display.h"
#include <cassert>
#include <cstdio>

struct Mock {
    int fault, call=0;
    bool operator()(unsigned long req, void* ptr) {
        if (++call==fault) return false;
        switch(req) {
        case DRM_IOCTL_MODE_GETRESOURCES: {
            auto &r=*static_cast<drm_mode_card_res*>(ptr);
            if (r.connector_id_ptr) *reinterpret_cast<uint32_t*>(r.connector_id_ptr)=11;
            r.count_connectors=(fault==10 || (fault==11 && call==2))?2:1;
            break;
        }
        case DRM_IOCTL_MODE_GETCONNECTOR: {
            auto &c=*static_cast<drm_mode_get_connector*>(ptr);
            assert(c.connector_id==11);
            c.connection=fault==12?0:1;
            c.encoder_id=12;
            c.connector_type=fault==13?DRM_MODE_CONNECTOR_eDP:DRM_MODE_CONNECTOR_DSI;
            c.connector_type_id=fault==14?2:1;
            break;
        }
        case DRM_IOCTL_MODE_GETENCODER:
            static_cast<drm_mode_get_encoder*>(ptr)->crtc_id=13;
            break;
        case DRM_IOCTL_MODE_GETCRTC: {
            auto &c=*static_cast<drm_mode_crtc*>(ptr);
            assert(c.crtc_id==13);
            c.mode_valid=fault!=15;
            c.mode.hdisplay=fault==16?1280:1080;
            c.mode.vdisplay=fault==17?960:1920;
            break;
        }
        case DRM_IOCTL_MODE_GET_LEASE: {
            auto &l=*static_cast<drm_mode_get_lease*>(ptr);
            assert(l.count_objects==4);
            auto v=reinterpret_cast<uint32_t*>(l.objects_ptr);
            v[0]=fault==18?16:11; v[1]=fault==19?17:13;
            v[2]=fault==20?0:14; v[3]=fault==21?14:15;
            l.count_objects=fault==22?5:fault==23?2:fault==0?3:4;
            break;
        }
        case DRM_IOCTL_MODE_GETPLANE:
            static_cast<drm_mode_get_plane*>(ptr)->crtc_id=fault==24?23:13;
            break;
        default: assert(false);
        }
        return true;
    }
};
int main() {
    assert(sm_saturn::upper(Mock{0}));
    assert(sm_saturn::upper(Mock{-1}));
    for(int i=1;i<=24;i++) if(i!=9) assert(!sm_saturn::upper(Mock{i}));
    puts("PASS 2 accepted top layouts, 23 refused layouts and query failures");
}

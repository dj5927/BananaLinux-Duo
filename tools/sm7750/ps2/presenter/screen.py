from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text().split('int main(void)')[0]
s=s.replace('static int source','static int flipped,bad;\nstatic int source')
s=s.replace('    case DRM_IOCTL_MODE_RMFB:', '''    case DRM_IOCTL_MODE_PAGE_FLIP: {
        struct drm_mode_crtc_page_flip *f=arg;
        assert(f->crtc_id==13 && (f->fb_id==21 || f->fb_id==22));
        flipped=f->fb_id-20;
        struct drm_event_vblank e={0};
        e.base.type=DRM_EVENT_FLIP_COMPLETE;e.base.length=sizeof e;
        e.crtc_id=bad?14:13;e.user_data=f->user_data;
        assert(pwrite(fd,&e,sizeof e,2*bytes)==sizeof e);
        assert(lseek(fd,2*bytes,SEEK_SET)==2*bytes);
        break;
    }
    case DRM_IOCTL_MODE_RMFB:''')
Path('screen.c').write_text(s+Path('pixels.c').read_text())

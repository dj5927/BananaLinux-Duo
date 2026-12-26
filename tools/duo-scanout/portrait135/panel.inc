/* Only the audited SDL2 top lease. Try before allocating any CPU readback. */
int BP_PortraitFrame(int w,int h)
{
    EGLint version=0;
    GLint source=-1;
    BP_Panel *pn=&bp_p[0];
    const char *flag=SDL_getenv("BANANA_PORTRAIT135");
    const char *owner=SDL_getenv(PORTRAIT_OWNER);
    if(!flag || SDL_strcmp(flag,"1") || !owner || SDL_strcmp(owner,"1") ||
       !bp_on || !bp_single || bp_rotation!=270 || bp_compact || bp_volume_enabled ||
       bp_fd<0 || pn->w!=1080 || pn->h!=1920 || !bp_test_mode() ||
       !((w==960 && h==540)||(w==1920 && h==1080)))return 0;
    if(bp_exact_test.failed || bp_exact_test.pending)return -1;
    if(bp_gpu_disabled)return 0;
    if(!eglGetCurrentContext() ||
       !eglQueryContext(eglGetCurrentDisplay(),eglGetCurrentContext(),
                        EGL_CONTEXT_CLIENT_VERSION,&version) || version<3)return 0;
    glGetIntegerv(GL_READ_FRAMEBUFFER_BINDING,&source);
    if(source!=0)return 0; /* preserve custom source FBO semantics */
    if(bp_gpu.render && (!current(&bp_gpu) || bp_gpu.width!=w || bp_gpu.height!=h)){
        if(portrait_close(&bp_gpu)<0)return -1;
    }
    if(!bp_gpu.render){
        int fds[2]={-1,-1},stride[2]={0,0},rc=0;
        for(int i=0;i<2;i++){
            struct drm_prime_handle ph;
            SDL_zero(ph);
            ph.handle=pn->buf[i].handle;
            ph.flags=DRM_CLOEXEC|DRM_RDWR;
            stride[i]=pn->buf[i].pitch;
            if(!ph.handle || !pn->buf[i].fb || stride[i]<4320 ||
               pn->buf[i].size<(Uint64)stride[i]*1920 ||
               bp_ioctl(DRM_IOCTL_PRIME_HANDLE_TO_FD,&ph))break;
            fds[i]=ph.fd;
        }
        if(fds[1]>=0)rc=portrait_open(&bp_gpu,fds,stride);
        for(int i=0;i<2;i++)if(fds[i]>=0)close(fds[i]);
        if(rc<0){bp_exact_test.failed=1;return -1;}
        if(!rc || bp_gpu.width!=w || bp_gpu.height!=h){
            bp_gpu_disabled=1;
            fprintf(stderr,"portrait135: import unavailable, use existing SDL presenter\n");
            return portrait_close(&bp_gpu);
        }
        fprintf(stderr,"portrait135: imported both upper buffers %dx%d\n",w,h);
    }
    return bp_test_present(NULL,0,w,h,2)<0?-1:1;
}

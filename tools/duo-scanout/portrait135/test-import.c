#define _POSIX_C_SOURCE 200809L
/* SPDX-License-Identifier: MIT */
/* Exercise the actual failure path with non-DMA descriptors. No render device. */
#include "portrait.h"
#include <assert.h>
#include <stdio.h>
#include <unistd.h>

int main(void)
{
    EGLDisplay d=eglGetDisplay(EGL_DEFAULT_DISPLAY);
    EGLint attrs[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_ES3_BIT_KHR,
        EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_SAMPLES,0,EGL_NONE};
    EGLConfig cfg;
    EGLint n;
    EGLint opts[]={EGL_WIDTH,960,EGL_HEIGHT,540,EGL_NONE};
    EGLint ctxopts[]={EGL_CONTEXT_CLIENT_VERSION,3,EGL_NONE};
    int fds[2],pitch[]={4352,4352};
    assert(eglInitialize(d,NULL,NULL) && eglChooseConfig(d,attrs,&cfg,1,&n) && n==1);
    EGLContext ctx=eglCreateContext(d,cfg,EGL_NO_CONTEXT,ctxopts);
    EGLSurface surf=eglCreatePbufferSurface(d,cfg,opts);
    assert(ctx && surf && eglMakeCurrent(d,surf,surf,ctx));
    struct portrait p={0};
    assert(pipe(fds)==0);

    for(int i=0;i<3;i++){
        glClearColor(1.0,0,1.0,1.0);
        glClear(GL_COLOR_BUFFER_BIT);
        assert(portrait_open(&p,fds,pitch)==0);
        assert(!p.render && eglGetCurrentContext()==ctx);
        assert(eglGetCurrentSurface(EGL_DRAW)==surf && eglGetCurrentSurface(EGL_READ)==surf);
        GLubyte color[4]={0};
        glReadPixels(0,0,1,1,GL_RGBA,GL_UNSIGNED_BYTE,color);
        assert(glGetError()==GL_NO_ERROR && color[0]==255 && !color[1] && color[2]==255);
    }
    assert(!close(fds[0]) && !close(fds[1]));
    FILE *a=tmpfile(), *b=tmpfile();
    assert(a && b);
    assert(!ftruncate(fileno(a),4352*1920));
    assert(!portrait_open(&p,(int[]){fileno(a),fileno(b)},pitch));
    int alias=dup(fileno(a));
    assert(alias>=0 && !portrait_open(&p,(int[]){fileno(a),alias},pitch));
    assert(!close(alias));
    assert(!fclose(a) && !fclose(b));
    assert(eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT));
    assert(eglDestroyContext(d,ctx) && eglDestroySurface(d,surf));
    assert(eglTerminate(d));
    puts("PASS unavailable import, original frame, context and descriptors retained");
}

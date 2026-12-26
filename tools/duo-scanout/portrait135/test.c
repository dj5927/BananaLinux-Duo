/* SPDX-License-Identifier: MIT */
#define PORTRAIT_TEST
#include "portrait.c"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>

static void run(EGLDisplay d, EGLConfig cfg, int w, int h)
{
    EGLint opts[]={EGL_WIDTH,w,EGL_HEIGHT,h,EGL_NONE};
    EGLint ctxopts[]={EGL_CONTEXT_CLIENT_VERSION,3,EGL_NONE};
    EGLContext ctx=eglCreateContext(d,cfg,EGL_NO_CONTEXT,ctxopts);
    EGLSurface surf=eglCreatePbufferSurface(d,cfg,opts);
    assert(ctx && surf && eglMakeCurrent(d,surf,surf,ctx));
    struct portrait p={0};
    int fds[]={5,6},pitch[]={4352,4352};
    assert(!portrait_open(&p,fds,(int[]){4316,4352}));
    assert(!portrait_open(&p,(int[]){5,5},pitch));
    if(w==640){
        assert(!portrait_open(&p,fds,pitch));
        goto end;
    }
    assert(portrait_open(&p,fds,pitch)==1);
    assert(!portrait_draw(&p,2));
    GLuint fb,tex;
    glGenFramebuffers(1,&fb);
    glGenTextures(1,&tex);
    unsigned char *src=malloc((size_t)w*h*4);
    unsigned char *out=malloc(1080*1920*4);
    assert(src && out);
    for(int frame=0;frame<4;frame++){
        for(int y=0;y<h;y++)for(int x=0;x<w;x++){
            unsigned char *v=src+4*(y*w+x);
            v[0]=x+frame*29;v[1]=y+frame*37;v[2]=(x^y)+frame*67;v[3]=255;
        }
        glDisable(GL_SCISSOR_TEST);
        glDisable(GL_DITHER);
        glBindTexture(GL_TEXTURE_2D,tex);
        glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,w,h,0,GL_RGBA,GL_UNSIGNED_BYTE,src);
        glBindFramebuffer(GL_READ_FRAMEBUFFER,fb);
        glFramebufferTexture2D(GL_READ_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,tex,0);
        assert(glCheckFramebufferStatus(GL_READ_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE);
        glBindFramebuffer(GL_DRAW_FRAMEBUFFER,0);
        glBlitFramebuffer(0,0,w,h,0,0,w,h,GL_COLOR_BUFFER_BIT,GL_NEAREST);
        glEnable(GL_SCISSOR_TEST);
        glScissor(3,4,15,17);
        glViewport(11,12,217,155);
        glBindFramebuffer(GL_DRAW_FRAMEBUFFER,fb);
        assert(glGetError()==GL_NO_ERROR);
        assert(portrait_draw(&p,frame&1)==1);
        assert(eglGetCurrentContext()==ctx);
        GLint v[4];
        glGetIntegerv(GL_VIEWPORT,v);
        assert(v[0]==11 && v[1]==12 && v[2]==217 && v[3]==155);
        glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING,v);
        assert((GLuint)v[0]==fb && glIsEnabled(GL_SCISSOR_TEST));
        glGetIntegerv(GL_TEXTURE_BINDING_2D,v);
        assert((GLuint)v[0]==tex);
        assert(enter(&p));
        glBindFramebuffer(GL_READ_FRAMEBUFFER,p.fb[frame&1]);
        glReadPixels(0,0,1080,1920,GL_RGBA,GL_UNSIGNED_BYTE,out);
        assert(glGetError()==GL_NO_ERROR && leave(&p));
        for(int y=0;y<1920;y++)for(int x=0;x<1080;x++){
            int sx=(1919-y)*w/1920,sy=h-1-x*h/1080;
            if(memcmp(src+4*(sy*w+sx),out+4*(y*1080+x),4)){
                fprintf(stderr,"FAIL %dx%d frame=%d at %d,%d expected=%d,%d got=%d,%d\n",
                    w,h,frame,x,y,src[4*(sy*w+sx)],src[4*(sy*w+sx)+1],out[4*(y*1080+x)],out[4*(y*1080+x)+1]);
                abort();
            }
        }
    }
    free(src);free(out);
    assert(!portrait_close(&p));
    assert(!portrait_draw(&p,0));
    printf("PASS %dx%d 4 frames, 8294400 pixels, GL state\n",w,h);
end:
    assert(eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT));
    assert(eglDestroyContext(d,ctx) && eglDestroySurface(d,surf));
}

int main(void)
{
    EGLDisplay d=eglGetDisplay(EGL_DEFAULT_DISPLAY);
    EGLint attrs[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_ES3_BIT_KHR,
        EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,0,EGL_SAMPLES,0,EGL_NONE};
    EGLConfig configs[128];
    EGLint n;
    assert(eglInitialize(d,NULL,NULL));
    for(int alpha=0;alpha<=8;alpha+=8){
        int found=0;
        assert(eglChooseConfig(d,attrs,configs,128,&n));
        for(int i=0;i<n;i++){
            EGLint a,r,s;
            assert(eglGetConfigAttrib(d,configs[i],EGL_ALPHA_SIZE,&a));
            assert(eglGetConfigAttrib(d,configs[i],EGL_RED_SIZE,&r));
            assert(eglGetConfigAttrib(d,configs[i],EGL_SAMPLES,&s));
            if(a!=alpha || r!=8 || s)continue;
            printf("alpha=%d\n",alpha);
            run(d,configs[i],640,480);
            run(d,configs[i],960,540);
            run(d,configs[i],1920,1080);
            found=1;
            break;
        }
        assert(found);
    }
    assert(eglTerminate(d));
}

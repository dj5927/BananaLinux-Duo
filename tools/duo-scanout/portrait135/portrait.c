/* SPDX-License-Identifier: MIT */
#include "portrait.h"
#include <string.h>
#include <sys/stat.h>

static const char vs[] =
    "#version 300 es\n"
    "void main(){vec2 pos=vec2((gl_VertexID<<1)&2,gl_VertexID&2);"
    "gl_Position=vec4(pos*2.0-1.0,0,1);}";
static const char fs[] =
    "#version 300 es\n"
    "precision highp int; precision highp float;"
    "uniform highp sampler2D frame; out vec4 pixel;"
    "void main(){ivec2 s=textureSize(frame,0);"
    "ivec2 q=ivec2(gl_FragCoord.yx);"
    "ivec2 src=s-1-q*s/ivec2(1920,1080);"
    "pixel=vec4(texelFetch(frame,src,0).rgb,1.0);}";

static GLuint shader(GLenum type, const char *text)
{
    GLuint id=glCreateShader(type);
    GLint ok=0;
    glShaderSource(id,1,&text,NULL);
    glCompileShader(id);
    glGetShaderiv(id,GL_COMPILE_STATUS,&ok);
    if(!ok){glDeleteShader(id);return 0;}
    return id;
}

static int setup(struct portrait *p)
{
    GLint ok=0;
    GLuint v=shader(GL_VERTEX_SHADER,vs), f=shader(GL_FRAGMENT_SHADER,fs);
    if(!v || !f)return 0;
    p->program=glCreateProgram();
    glAttachShader(p->program,v);
    glAttachShader(p->program,f);
    glLinkProgram(p->program);
    glDeleteShader(v);
    glDeleteShader(f);
    glGetProgramiv(p->program,GL_LINK_STATUS,&ok);
    if(!ok)return 0;
    glUseProgram(p->program);
    glUniform1i(glGetUniformLocation(p->program,"frame"),0);
    glDisable(GL_DITHER);
    glViewport(0,0,1080,1920);
    glGenTextures(1,&p->texture);
    glBindTexture(GL_TEXTURE_2D,p->texture);
    glTexStorage2D(GL_TEXTURE_2D,1,GL_RGBA8,p->width,p->height);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
    glGenFramebuffers(2,p->fb);
    glGenRenderbuffers(2,p->rb);
    return glGetError()==GL_NO_ERROR;
}

#ifndef PORTRAIT_TEST
static int import_buffer(struct portrait *p,int fd,int pitch)
{
    PFNEGLCREATEIMAGEKHRPROC create=(PFNEGLCREATEIMAGEKHRPROC)eglGetProcAddress("eglCreateImageKHR");
    PFNEGLDESTROYIMAGEKHRPROC destroy=(PFNEGLDESTROYIMAGEKHRPROC)eglGetProcAddress("eglDestroyImageKHR");
    typedef void (*bind_image)(GLenum,void *);
    bind_image bind=(bind_image)eglGetProcAddress("glEGLImageTargetRenderbufferStorageOES");
    EGLImageKHR image;
    const EGLint attrs[]={
        EGL_WIDTH,1080,EGL_HEIGHT,1920,EGL_LINUX_DRM_FOURCC_EXT,0x34325258,
        EGL_DMA_BUF_PLANE0_FD_EXT,fd,EGL_DMA_BUF_PLANE0_OFFSET_EXT,0,
        EGL_DMA_BUF_PLANE0_PITCH_EXT,pitch,EGL_NONE};
    const char *ext=eglQueryString(p->display,EGL_EXTENSIONS);
    if(!create || !destroy || !bind || !ext || !strstr(ext,"EGL_EXT_image_dma_buf_import"))return 0;
    image=create(p->display,EGL_NO_CONTEXT,EGL_LINUX_DMA_BUF_EXT,NULL,attrs);
    if(image==EGL_NO_IMAGE_KHR)return 0;
    bind(GL_RENDERBUFFER,image);
    return destroy(p->display,image) && glGetError()==GL_NO_ERROR;
}
#endif

static int current(const struct portrait *p)
{
    return p && p->render && p->owner==eglGetCurrentContext() &&
        p->display==eglGetCurrentDisplay() && p->surface==eglGetCurrentSurface(EGL_DRAW) &&
        p->surface==eglGetCurrentSurface(EGL_READ);
}

static int enter(struct portrait *p)
{
    return eglMakeCurrent(p->display,p->surface,p->surface,p->render);
}

static int leave(struct portrait *p)
{
    return eglMakeCurrent(p->display,p->surface,p->surface,p->owner);
}

int portrait_close(struct portrait *p)
{
    if(!p || !p->render)return 0;
    if(!eglDestroyContext(p->display,p->render))return -1;
    memset(p,0,sizeof *p);
    return 0;
}

int portrait_open(struct portrait *p, const int fds[2], const int strides[2])
{
    EGLint id, count, flags, samples;
    EGLConfig config;
    int ok;
    EGLint find[]={EGL_CONFIG_ID,0,EGL_NONE};
    const EGLint es3[]={EGL_CONTEXT_CLIENT_VERSION,3,EGL_NONE};
    if(!p || p->render || !fds || !strides || fds[0]<0 || fds[1]<0 ||
       fds[0]==fds[1] || strides[0]<4320 || strides[1]<4320 ||
       strides[0]%4 || strides[1]%4 || eglQueryAPI()!=EGL_OPENGL_ES_API)return 0;
#ifndef PORTRAIT_TEST
    /* Both descriptors are exported by the upper lease, never supplied by
     * the menu. A permissive EGL importer can accept unusable descriptors. */
    {
        struct stat st[2];
        for(int i=0;i<2;i++){
            if(fstat(fds[i],&st[i]) || st[i].st_size<(int64_t)strides[i]*1920)return 0;
        }
        if(st[0].st_dev==st[1].st_dev && st[0].st_ino==st[1].st_ino)return 0;
    }
#endif
    p->owner=eglGetCurrentContext();
    p->display=eglGetCurrentDisplay();
    p->surface=eglGetCurrentSurface(EGL_DRAW);
    if(!p->owner || !p->surface || p->surface!=eglGetCurrentSurface(EGL_READ))return 0;
    if(!eglQuerySurface(p->display,p->surface,EGL_WIDTH,&p->width) ||
       !eglQuerySurface(p->display,p->surface,EGL_HEIGHT,&p->height) ||
       !eglQuerySurface(p->display,p->surface,EGL_CONFIG_ID,&id))return 0;
    if(!((p->width==960 && p->height==540)||(p->width==1920 && p->height==1080)))return 0;
    find[1]=id;
    if(!eglChooseConfig(p->display,find,&config,1,&count) || count!=1 ||
       !eglGetConfigAttrib(p->display,config,EGL_SURFACE_TYPE,&flags) ||
       !(flags&EGL_PBUFFER_BIT) ||
       !eglGetConfigAttrib(p->display,config,EGL_SAMPLES,&samples) || samples)return 0;
    p->render=eglCreateContext(p->display,config,EGL_NO_CONTEXT,es3);
    if(!p->render)return 0;
    if(!enter(p))return portrait_close(p);
    ok=setup(p);
    for(unsigned i=0;ok && i<2;i++){
        glBindRenderbuffer(GL_RENDERBUFFER,p->rb[i]);
#ifdef PORTRAIT_TEST
        glRenderbufferStorage(GL_RENDERBUFFER,GL_RGBA8,1080,1920);
#else
        if(!import_buffer(p,fds[i],strides[i])){ok=0;break;}
#endif
        glBindFramebuffer(GL_DRAW_FRAMEBUFFER,p->fb[i]);
        glFramebufferRenderbuffer(GL_DRAW_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_RENDERBUFFER,p->rb[i]);
        ok=glCheckFramebufferStatus(GL_DRAW_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE &&
           glGetError()==GL_NO_ERROR;
    }
    if(!leave(p))return -1;
    if(!ok)return portrait_close(p);
    return 1;
}

int portrait_draw(struct portrait *p, unsigned back)
{
    int ok;
    if(back>1 || !current(p) || !enter(p))return 0;
    glBindFramebuffer(GL_READ_FRAMEBUFFER,0);
    glBindFramebuffer(GL_DRAW_FRAMEBUFFER,p->fb[back]);
    glCopyTexSubImage2D(GL_TEXTURE_2D,0,0,0,0,0,p->width,p->height);
    glDrawArrays(GL_TRIANGLES,0,3);
    /* The caller may only submit a flip after the DMA target is complete. */
    glFinish();
    ok=glGetError()==GL_NO_ERROR;
    if(!leave(p))return -1;
    return ok;
}

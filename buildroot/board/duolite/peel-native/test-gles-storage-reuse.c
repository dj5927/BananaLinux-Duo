// SPDX-License-Identifier: GPL-3.0-or-later
// Synthetic compute->vertex->reused-SSBO draw model, no guest/ROM/asset.
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES3/gl31.h>
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>

static GLuint shader(GLenum type,const char *src) {
 GLuint s=glCreateShader(type);glShaderSource(s,1,&src,0);glCompileShader(s);
 GLint ok;glGetShaderiv(s,GL_COMPILE_STATUS,&ok);
 if(!ok){char log[4096];glGetShaderInfoLog(s,sizeof log,0,log);fprintf(stderr,"%s\n",log);abort();}
 return s;
}
static GLuint program(GLuint a,GLuint b) {
 GLuint p=glCreateProgram();glAttachShader(p,a);if(b)glAttachShader(p,b);glLinkProgram(p);
 GLint ok;glGetProgramiv(p,GL_LINK_STATUS,&ok);assert(ok);return p;
}
int main(void) {
 EGLDisplay d=eglGetPlatformDisplay(EGL_PLATFORM_SURFACELESS_MESA,0,0);
 assert(d!=EGL_NO_DISPLAY && eglInitialize(d,0,0));assert(eglBindAPI(EGL_OPENGL_ES_API));
 EGLConfig cfg;EGLint count;
 EGLint attrs[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_ES3_BIT,
                 EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_NONE};
 assert(eglChooseConfig(d,attrs,&cfg,1,&count)&&count==1);
 EGLint ca[]={EGL_CONTEXT_CLIENT_VERSION,3,EGL_NONE};
 EGLint pa[]={EGL_WIDTH,8,EGL_HEIGHT,4,EGL_NONE};
 EGLContext c=eglCreateContext(d,cfg,EGL_NO_CONTEXT,ca);assert(c!=EGL_NO_CONTEXT);
 EGLSurface surf=eglCreatePbufferSurface(d,cfg,pa);assert(surf!=EGL_NO_SURFACE);
 assert(eglMakeCurrent(d,surf,surf,c));
 GLuint cp=program(shader(GL_COMPUTE_SHADER,
   "#version 310 es\nlayout(local_size_x=1) in; layout(std430,binding=0) buffer V{vec4 pos[3];}; "
   "uniform int passno; void main(){float x=passno==0?-1.0:0.0;"
   "pos[0]=vec4(x,-1,0,1);pos[1]=vec4(x+1.0,-1,0,1);pos[2]=vec4(x,1,0,1);}"),0);
 GLuint gp=program(shader(GL_VERTEX_SHADER,
   "#version 310 es\nlayout(location=0) in vec4 pos; void main(){gl_Position=pos;}"),
   shader(GL_FRAGMENT_SHADER,
   "#version 310 es\nprecision highp float;uniform vec4 color;out vec4 frag;void main(){frag=color;}"));
 GLuint buf,vao;glGenBuffers(1,&buf);glBindBuffer(GL_SHADER_STORAGE_BUFFER,buf);
 glBufferData(GL_SHADER_STORAGE_BUFFER,48,0,GL_DYNAMIC_COPY);glBindBufferBase(GL_SHADER_STORAGE_BUFFER,0,buf);
 glGenVertexArrays(1,&vao);glBindVertexArray(vao);glBindBuffer(GL_ARRAY_BUFFER,buf);
 glVertexAttribPointer(0,4,GL_FLOAT,GL_FALSE,16,0);glEnableVertexAttribArray(0);
 glViewport(0,0,8,4);glClearColor(0,0,0,1);glClear(GL_COLOR_BUFFER_BIT);
 for(int i=0;i<2;i++) {
   glUseProgram(cp);glUniform1i(glGetUniformLocation(cp,"passno"),i);
   // Exact two barrier directions in the proposed fix.
   glMemoryBarrier(GL_SHADER_STORAGE_BARRIER_BIT);
   glDispatchCompute(1,1,1);
   glMemoryBarrier(GL_VERTEX_ATTRIB_ARRAY_BARRIER_BIT);
   glUseProgram(gp);glUniform4f(glGetUniformLocation(gp,"color"),i==0,i==1,0,1);
   glDrawArrays(GL_TRIANGLES,0,3);
 }
 unsigned char px[4];
 glReadPixels(0,0,1,1,GL_RGBA,GL_UNSIGNED_BYTE,px);assert(px[0]>240&&px[1]<16);
 glReadPixels(4,0,1,1,GL_RGBA,GL_UNSIGNED_BYTE,px);assert(px[0]<16&&px[1]>240);
 assert(glGetError()==GL_NO_ERROR);
 printf("PASS synthetic GLES compute/vertex/read/overwrite order on %s (not Adreno or guest)\n",glGetString(GL_RENDERER));
 eglTerminate(d);
}

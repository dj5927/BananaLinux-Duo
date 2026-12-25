#include "surface.h"
int main(int argc,char **argv){
    assert(argc==2);
    int scale=atoi(argv[1]),w=1920/scale,h=1080/scale;
    char value[32];
    source=memfd_create("display",MFD_CLOEXEC);
    assert(source>=3 && !ftruncate(source,2*bytes+4096));
    snprintf(value,sizeof value,"%d",source);
    setenv("BANANA_DRM_LEASE_FD",value,1);
    assert(!SDL_Init(SDL_INIT_VIDEO));
    SDL_Window *win=SDL_CreateWindow("PS2",0,0,w,h,0);
    assert(win);
    SDL_Surface *s=SDL_GetWindowSurface(win);
    Uint32 *src=malloc(w*h*4);
    assert(src && s && s->w==w && s->h==h);
    for(int i=0;i<w*h;i++)src[i]=0xff000000|((i*7919u)&0xffffff);
    assert(copy_rgba(s,src,w-1,h)<0 && !copy_rgba(s,src,w,h));
    if(SDL_UpdateWindowSurface(win)){puts(SDL_GetError());return 1;}
    assert(flipped);
    Uint32 *dst=mmap(NULL,bytes,PROT_READ,MAP_SHARED,source,(flipped-1)*bytes);
    assert(dst!=MAP_FAILED);
    for(int y=0;y<1920;y++)for(int x=0;x<1080;x++){
        Uint32 p=src[(x/scale)*w+w-1-y/scale];
        Uint32 expected=((p&255)<<16)|(p&0xff00)|((p>>16)&255);
        assert((dst[y*1080+x]&0xffffff)==expected);
    }
    bad=1;
    assert(SDL_UpdateWindowSurface(win)<0);
    bad=0;
    assert(SDL_UpdateWindowSurface(win)<0);
    SDL_DestroyWindow(win);SDL_Quit();
    puts("PASS 2073600 pixels, wrong CRTC rejected, stopped after invalid acknowledgement");
}

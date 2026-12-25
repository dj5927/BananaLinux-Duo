// Private Duo Lite owner-only ARMSX2 frame presenter (no emulator or card master).
#define _GNU_SOURCE
#include <SDL3/SDL.h>
#include <dlfcn.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <signal.h>
#include <stdatomic.h>
enum { W=640,H=360,N=W*H*4,OFFSET=64 };
static volatile sig_atomic_t stop;
static void halt(int sig){(void)sig;stop=1;}
int main(void){
    const char *mode=getenv("BANANA_OWNER_GPU_SA_LEASE"), *fdstr=getenv("BANANA_OWNER_ARMSX2_FRAME_FD"), *work=getenv("BANANA_OWNER_ARMSX2_WORKDIR");
    char *end=NULL;long fd=fdstr?strtol(fdstr,&end,10):-1;
    struct stat st;
    if(!mode || strcmp(mode,"duolite-gles-v1") || !work || strncmp(work,"/run/banana/owner-armsx2-",25) ||
       !work[25] || strchr(work+25,'/') || lstat(work,&st) || !S_ISDIR(st.st_mode) || st.st_uid || (st.st_mode&077) ||
       !fdstr || !end || *end || fd<3 || fd>1048576 || fstat((int)fd,&st) || !S_ISREG(st.st_mode) || st.st_size!=OFFSET+N)
       return 69;
    int seals=fcntl((int)fd,F_GET_SEALS);
    if(seals<0 || (seals&(F_SEAL_GROW|F_SEAL_SHRINK|F_SEAL_SEAL))!=(F_SEAL_GROW|F_SEAL_SHRINK|F_SEAL_SEAL))return 69;
    Dl_info info={0};
    if(!dladdr((void*)SDL_Init,&info) || !info.dli_fname || strcmp(info.dli_fname,"/usr/lib/banana/owner-gpu-test/libSDL3.so.0"))return 69;
    const char *marker="/etc/banana/owner-gpu-test";
    if(lstat(marker,&st) || !S_ISREG(st.st_mode) || st.st_uid || (st.st_mode&022))return 69;
    FILE *fp=fopen(marker,"r");char line[64]={0};
    bool admitted=fp && fgets(line,sizeof line,fp) && !strcmp(line,"duolite-owner-gpu-test-v1\n") && fgetc(fp)==EOF;
    if(fp)fclose(fp);
    if(!admitted)return 69;
    unsigned char *shared=mmap(NULL,OFFSET+N,PROT_READ,MAP_SHARED,(int)fd,0);
    if(shared==MAP_FAILED)return 69;
    char ready[256],quit[256];
    if(snprintf(ready,sizeof ready,"%s/ready",work)>=(int)sizeof ready || snprintf(quit,sizeof quit,"%s/quit",work)>=(int)sizeof quit)return 69;
    signal(SIGTERM,halt);signal(SIGINT,halt);signal(SIGHUP,halt);
    SDL_SetHintWithPriority(SDL_HINT_VIDEO_DRIVER,"kmsdrm",SDL_HINT_OVERRIDE);
    if(!SDL_Init(SDL_INIT_VIDEO)){fprintf(stderr,"owner ARMSX2 presenter init: %s\n",SDL_GetError());return 69;}
    if(!SDL_GetCurrentVideoDriver() || strcmp(SDL_GetCurrentVideoDriver(),"kmsdrm"))return 69;
    int count=0;SDL_DisplayID *ids=SDL_GetDisplays(&count);
    if(!ids||count!=1){SDL_free(ids);return 69;}
    const SDL_DisplayMode *m=SDL_GetCurrentDisplayMode(ids[0]);
    if(!m||m->w!=1080||m->h!=1920){SDL_free(ids);return 69;}SDL_free(ids);
    SDL_Window *win=SDL_CreateWindow("ARMSX2 owner test",1080,1920,SDL_WINDOW_FULLSCREEN);
    SDL_Renderer *ren=win?SDL_CreateRenderer(win,"opengles2"):NULL;
    SDL_Texture *tex=ren?SDL_CreateTexture(ren,SDL_PIXELFORMAT_RGBA32,SDL_TEXTUREACCESS_STREAMING,W,H):NULL;
    if(!tex){fprintf(stderr,"owner ARMSX2 presenter window: %s\n",SDL_GetError());return 69;}
    unsigned char *pixels=malloc(N);
    if(!pixels)return 69;
    uint64_t *seq=(uint64_t*)shared, last=0;
    const SDL_FRect rect={-420.0f,420.0f,1920.0f,1080.0f};
    int rc=0;bool first=true;
    while(!stop && access(quit,F_OK)!=0){
        SDL_Event e;while(SDL_PollEvent(&e))if(e.type==SDL_EVENT_QUIT)stop=1;
        uint64_t a=__atomic_load_n(seq,__ATOMIC_ACQUIRE);
        if(!a || (a&1) || a==last){SDL_Delay(5);continue;}
        memcpy(pixels,shared+OFFSET,N);
        __atomic_thread_fence(__ATOMIC_SEQ_CST);
        uint64_t b=__atomic_load_n(seq,__ATOMIC_ACQUIRE);
        if(a!=b || (b&1))continue;
        if(!SDL_UpdateTexture(tex,NULL,pixels,W*4) || !SDL_SetRenderDrawColor(ren,0,0,0,255) ||
           !SDL_RenderClear(ren) || !SDL_RenderTextureRotated(ren,tex,NULL,&rect,270.0,NULL,SDL_FLIP_NONE) ||
           !SDL_RenderPresent(ren)){fprintf(stderr,"owner ARMSX2 frame present failed: %s\n",SDL_GetError());rc=1;break;}
        last=b;
        if(first){int r=open(ready,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);if(r>=0)close(r);first=false;}
    }
    free(pixels);SDL_DestroyTexture(tex);SDL_DestroyRenderer(ren);SDL_DestroyWindow(win);SDL_Quit();
    munmap(shared,OFFSET+N);
    return rc;
}

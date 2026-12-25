from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])
if hashlib.sha256(p.read_bytes()).hexdigest()!='8d0cdea6f6b7f50744051e736128e7c853ecf8b727a0fe9a93c35f9734d151ef':
    raise ValueError("unexpected PS31 presenter")
s=p.read_text().replace('Duo Lite','SM7750').replace('#include <SDL3/SDL.h>','#include <SDL2/SDL.h>\n#include <stdbool.h>\n#include <time.h>')
s=s.replace('duolite-gles-v1','sm7750-ps2-v1').replace('BANANA_OWNER_GPU_SA_LEASE','BANANA_SM7750_PS2_PRESENT')
s=s.replace('st.st_uid || (st.st_mode&077)','geteuid()!=1000 || getegid()!=1000 || st.st_uid!=geteuid() || (st.st_mode&077)')
s=s.replace('/usr/lib/banana/owner-gpu-test/libSDL3.so.0','/usr/lib/banana/sm7750-ps2-test/presenter/libSDL2-2.0.so.0')
s=s.replace('/etc/banana/owner-gpu-test','/etc/banana/sm7750-ps2-owner-test').replace('duolite-owner-gpu-test-v1','sm7750-ps2-owner-test-v1')
s=s.replace('int main(void){','''static uint64_t ticks(void){
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC,&t);
    return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;
}
#include "surface.h"
int main(void){''')
a=s.index('    SDL_SetHintWithPriority')
b=s.index('    unsigned char *pixels=',a)
s=s[:a]+'''    if(SDL_setenv("SDL_VIDEODRIVER","dummy",1) || SDL_Init(SDL_INIT_VIDEO))return 69;
    SDL_DisplayMode m;
    if(SDL_GetNumVideoDisplays()!=1 || SDL_GetCurrentDisplayMode(0,&m) || m.w!=1920 || m.h!=1080)return 69;
    SDL_Window *win=SDL_CreateWindow("PS2",0,0,W,H,0);
    SDL_Surface *surface=win?SDL_GetWindowSurface(win):NULL;
    if(!surface || surface->w!=W || surface->h!=H)return 69;
'''+s[b:]
s=s.replace('    const SDL_FRect rect={-420.0f,420.0f,1920.0f,1080.0f};','').replace('SDL_EVENT_QUIT','SDL_QUIT').replace('SDL_GetTicksNS()','ticks()')
a=s.index('        if(!SDL_UpdateTexture')
b=s.index('        const uint64_t done=',a)
s=s[:a]+'''        if(copy_rgba(surface,pixels,W,H)){rc=1;break;}
        const uint64_t upload_end=ticks();
        if(SDL_UpdateWindowSurface(win)){fprintf(stderr,"PS2 flip: %s\\n",SDL_GetError());rc=1;break;}
'''+s[b:]
s=s.replace('SDL_DestroyTexture(tex);SDL_DestroyRenderer(ren);','').replace('if(r>=0)close(r);first=false;','if(r<0){rc=1;break;}close(r);first=false;')
Path('present.c').write_text(s)

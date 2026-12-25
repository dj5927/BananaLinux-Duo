"""Run after sa-display/port.py on an isolated SDL2 tree."""
from pathlib import Path
p=Path('sdl/src/video/dummy/SDL_bananapanels.c')
s=p.read_text()
def replace(old,new):
    global s
    if s.count(old)!=1: raise ValueError(old)
    s=s.replace(old,new)

replace('static int bp_test_mode(void) {','''static int ps2_owner(void) {
    const char *mode=SDL_getenv("BANANA_SM7750_PS2_PRESENT");
    return mode && !SDL_strcmp(mode,"sm7750-ps2-v1");
}
static int bp_test_mode(void) {''')
replace('return bp_compact||','return ps2_owner()||bp_compact||')
replace('    const int half=gl','''    const int ps2=ps2_owner();
    const int half=gl''')
replace('(bp_compact?(gl||w!=640||h!=480):(!half&&(w!=1920||h!=1080)))',
        '(ps2?(gl||bp_compact||!((w==640&&h==360)||(w==960&&h==540))):(bp_compact?(gl||w!=640||h!=480):(!half&&(w!=1920||h!=1080))))')
replace('    if(half) {','''    if(ps2) {
        /* SDL RGB888 surface, top row first. Expand directly to the upper portrait buffer. */
        int scale=w==640?3:2, x,y,k;
        Uint8 *base=pn->buf[back].map;
        int stride=pn->buf[back].pitch;
        if(stride<4320){bp_exact_test.failed=1;return SDL_SetError("short output pitch");}
        for(y=0;y<w;y++){
            Uint32 *dst=(Uint32 *)(base+(size_t)(y*scale)*stride);
            for(x=0;x<h;x++){
                Uint32 px=((const Uint32 *)((const Uint8 *)pixels+(size_t)x*pitch))[w-1-y];
                dst[x*scale]=dst[x*scale+1]=px;
                if(scale==3)dst[x*scale+2]=px;
            }
            for(k=1;k<scale;k++)SDL_memcpy((Uint8 *)dst+k*stride,dst,4320);
        }
    } else if(half) {''')
p.write_text(s)

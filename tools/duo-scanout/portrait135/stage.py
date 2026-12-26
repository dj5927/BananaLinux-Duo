from pathlib import Path
import sys,hashlib,shutil

here=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve(strict=True)
assert root.parent.name=='portrait135'
pins={
    'sat':('9b1b8d060d742f3566d86750459cb8afeaded657b70ac309abcd6c126c9ce224',
           'e1040dfa652999c0aa8f9a2dc2c2d976ab240e81ec139c166dcc18c11a1a95d8'),
    'dc':('f623b40c1b849d8590dc0ef111a276bb44c26f7a320f74cd9e66057cfab0cfc3',
          'a78e5e8e037bfe7cc9d141fe5e8bb4039bfcb39a256f1b5353936fe51833557d')}
video=root/'src/video'
panel=video/'dummy/SDL_bananapanels.c'
swap=video/'offscreen/SDL_offscreenopengles.c'
if tuple(hashlib.sha256(p.read_bytes()).hexdigest() for p in (panel,swap))!=pins[root.name]:
    raise ValueError('wrong panel or GLES source')
for name in ('portrait.h','portrait.c'):
    shutil.copyfile(here/name,panel.parent/name)
s=panel.read_text()
owner='BANANA_SATURN_OWNER_TEST' if root.name=='sat' else 'BANANA_FLYCAST_OWNER_TEST'
s=s.replace('#include "SDL_bananaownerflip.h"',f'''#include "SDL_bananaownerflip.h"
#define PORTRAIT_OWNER "{owner}"
#include "portrait.c"
static struct portrait bp_gpu;
static int bp_gpu_disabled;
int BP_PortraitFrame(int w,int h);''')
s=s.replace('    bp_volume_enabled = SDL_FALSE;', '''    portrait_close(&bp_gpu);
    bp_gpu_disabled=0;
    bp_volume_enabled = SDL_FALSE;''',1)
s=s.replace('!pixels||pitch<w*4||!pn->buf[back].map||',
            '(gl!=2 && (!pixels||pitch<w*4))||!pn->buf[back].map||')
s=s.replace('    bp_single_pixels(pn,back,pixels,pitch,w,h,gl);','''    if(gl==2){
        if(portrait_draw(&bp_gpu,back)!=1){
            bp_exact_test.failed=1;
            return SDL_SetError("portrait135: rendering failed");
        }
    }else bp_single_pixels(pn,back,pixels,pitch,w,h,gl);''')
start=s.index('static int bp_test_present(')
i=s.index('\n}\n',start)+3
s=s[:i]+(here/'panel.inc').read_text()+s[i:]
if root.name=='sat':
    s=s.replace('    begin=SDL_GetPerformanceCounter();','    if(gl==2)read_ticks=0;\n    begin=SDL_GetPerformanceCounter();')
assert s.count('portrait_draw(&bp_gpu')==1 and s.count('(gl!=2 &&')==1
panel.write_text(s)
s=swap.read_text()
anchor='            if (!readPixels) {'
assert s.count(anchor)==1
swap.write_text(s.replace(anchor,'''#ifdef SDL_BANANA_DUOLITE
            {
            extern int BP_PortraitFrame(int w,int h);
            int gpu=BP_PortraitFrame(window->w,window->h);
            if(gpu<0)return SDL_SetError("portrait135: stopped upper presentation");
            if(gpu>0)return SDL_EGL_SwapBuffers(_this,offscreen_wind->egl_surface);
            }
#endif
'''+anchor))
p=root/'Makefile'
orig=root.parent.parent/'perf-satdc'/root.name
s=p.read_text()
assert str(orig) in s
p.write_text(s.replace(str(orig),str(root)).replace('EXTRA_LDFLAGS =  -lm -lpthread','EXTRA_LDFLAGS =  -lm -lpthread -lEGL -lGLESv2'))

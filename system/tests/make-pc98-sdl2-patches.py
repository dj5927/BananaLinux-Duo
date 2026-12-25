#!/usr/bin/env python3
"""Generate exact sequential patch from the sealed SDL2 source and reviewed 0008."""
import difflib, pathlib, subprocess, sys, shutil
root=pathlib.Path(__file__).resolve().parents[2]
src=pathlib.Path(sys.argv[1]); scratch=pathlib.Path(sys.argv[2]); strict=pathlib.Path(sys.argv[3])
rel='src/video/dummy/SDL_bananapanels.c'; header='src/video/dummy/SDL_bananaportrait.h'
old=(src/rel).read_text(); new=old
def change(a,b):
    global new
    assert new.count(a)==1,a
    new=new.replace(a,b)
def diff(a,b,rel):
    return ''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='a/'+rel if a else '/dev/null',tofile='b/'+rel))
def write_patch(name,text):
    (root/'buildroot/patches/sdl2'/name).write_text(text)
change('#include "SDL_bananapanels.h"','#include "SDL_bananapanels.h"\n#ifdef SDL_BANANA_DUOLITE\n#include "SDL_bananaportrait.h"\n#endif')
change('static SDL_bool bp_volume_enabled;','static SDL_bool bp_volume_enabled;\nstatic int bp_compact;')
change('    bp_volume_enabled = SDL_FALSE;','    bp_volume_enabled = SDL_FALSE;\n    bp_compact = 0;')
change('    if (!bp_p[0].conn || bp_p[0].w != 1080 || bp_p[0].h != 1920 || !bp_duo_valid_lease(&bp_p[0])) goto invalid_lease;', '''    if (!bp_p[0].conn || bp_p[0].w != 1080 || bp_p[0].h != 1920 || !bp_duo_valid_lease(&bp_p[0])) goto invalid_lease;
    {
        const char *logical = SDL_getenv("SDL_BANANA_TOP_LOGICAL");
        const char *session = SDL_getenv("BANANA_KYUHACHI_LITE_SESSION");
        if (logical && *logical) {
            if (!session || SDL_strcmp(session,"kyuhachi-lite-private-v1") || SDL_strcmp(logical,"640x480"))
                goto invalid_lease;
            bp_compact = 1;
        }
    }''')
change('    *w = bp_W; *h = bp_H;','''#ifdef SDL_BANANA_DUOLITE
    if (bp_compact) { bp_W=640; bp_H=480; }
#endif
    *w = bp_W; *h = bp_H;''')
change('    left = (vw-fw)/2; top = (vh-fh)/2;','''    left = (vw-fw)/2; top = (vh-fh)/2;
#ifdef SDL_BANANA_DUOLITE
    if (bp_rotation==270 && banana_portrait_tile(pn->buf[back].map,pn->buf[back].pitch,pn->w,pn->h,
                                                pixels,pitch,w,h,gl,BP_read_bgra)) {
        bp_draw_volume(pn,back);
        return;
    }
#endif''')
h=(root/'system/tests/pc98-portrait-tile.h').read_text()
# Keep the old context around the strict 0008 insertion points intact.
write_patch('0007-duolite-tiled-portrait-compact-owner.patch',diff('',h,header)+diff(old,new,rel))
for path in [rel,'src/video/offscreen/SDL_offscreenopengles.c']:
    (scratch/path).parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(src/path,scratch/path)
(scratch/rel).write_text(new);(scratch/header).write_text(h)
subprocess.run(['patch','-p1','--fuzz=0','-i',str(strict)],cwd=scratch,check=True)
old=(scratch/rel).read_text(); new=old
change('    return (g&&!SDL_strcmp(g,"1"))||(d&&!SDL_strcmp(d,"1"))||(sa&&!SDL_strcmp(sa,"1"));','    return bp_compact||(g&&!SDL_strcmp(g,"1"))||(d&&!SDL_strcmp(d,"1"))||(sa&&!SDL_strcmp(sa,"1"));')
change('    if(!bp_single||bp_rotation!=270||pn->w!=1080||pn->h!=1920||w!=1920||h!=1080||','    if(!bp_single||bp_rotation!=270||pn->w!=1080||pn->h!=1920||\n       (bp_compact?(gl||w!=640||h!=480):(w!=1920||h!=1080))||')
write_patch('0010-duolite-kyuhachi-strict-compact-owner.patch',diff(old,new,rel)); (scratch/rel).write_text(new)

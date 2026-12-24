#!/usr/bin/env python3
"""Mock exact patched GL2 scope and project a controller/state popup, no DRM."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def function(source, signature):
    match = re.search(r"(?m)^" + re.escape(signature) + r"\([^;]*?\)\s*\{", source)
    assert match, signature
    depth = 1
    end = match.end()
    while depth:
        depth += (source[end] == "{") - (source[end] == "}")
        end += 1
    return source[match.start():end]


FIXTURE = r'''
#include <stdbool.h>
#include <assert.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include "gfx/duolite_osd.h"
#include "gfx/duolite_ozone.h"
typedef struct {
   struct video_viewport vp;
   bool duo_ozone_active;
   struct context { const char *ident; } *ctx_driver;
   unsigned video_width, video_height;
} gl2_t;
enum { GL_VIEWPORT=1, GL_SCISSOR_BOX, GL_SCISSOR_TEST };
static int viewport[]={21,32,741,985}, clip[]={4,13,773,964};
static bool test_on = true;
#define string_is_equal(a,b) ((a) && (b) && !strcmp((a),(b)))
static bool glIsEnabled(int n) { assert(n==GL_SCISSOR_TEST); return test_on; }
static void glGetIntegerv(int n, int *v) {
   memcpy(v,n==GL_VIEWPORT ? viewport : clip,4*sizeof(int));
}
static void glScissor(int x,int y,int w,int h) {
   int v[]={x,y,w,h}; memcpy(clip,v,sizeof(v));
}
static void glViewport(int x,int y,int w,int h) {
   int v[]={x,y,w,h}; memcpy(viewport,v,sizeof(v));
}
static void glEnable(int n) { assert(n==GL_SCISSOR_TEST); test_on=true; }
static void glDisable(int n) { assert(n==GL_SCISSOR_TEST); test_on=false; }
static void gl2_set_viewport(gl2_t *gl,unsigned w,unsigned h,bool full,bool rotate,bool scale) {
   assert(gl->duo_ozone_active && w==1080 && h==1920 && full && !rotate && !scale);
   /* This is the logical size/real viewport branch of the old Ozone patch. */
   gl->vp.x=gl->vp.y=0;
   gl->vp.width=gl->vp.full_width=h;
   gl->vp.height=gl->vp.full_height=w;
   glViewport(0,0,w,h);
}
'''
TEST = r'''
static void check_rect(int x,int y,int w,int h) {
   int nx,ny,nw,nh;
   assert(duo_ozone_rotate_rect(x,1080-y-h,w,h,1080,&nx,&ny,&nw,&nh));
   assert(nx==y && ny==x && nw==h && nh==w);
}
// x in the logical landscape maps to physical portrait Y, not to its X.
static void check_text_baseline(void) {
   math_matrix_4x4 landscape, native;
   matrix_4x4_ortho(landscape,0,1,0,1,-1,1);
   duo_ozone_rotate_mvp(&native,&landscape);
   assert(fabsf(MAT_ELEM_4X4(native,0,0)) < 1e-6f);
   assert(fabsf(MAT_ELEM_4X4(native,1,0)-2.f) < 1e-6f);
   assert(fabsf(MAT_ELEM_4X4(native,0,1)+2.f) < 1e-6f);
   // Leaving the glyph projection as identity is the original sideways bug.
   assert(fabsf(MAT_ELEM_4X4(landscape,1,0)) < 1e-6f);
}
int main(void) {
   struct context kms={"kms"}, wrong={"wayland"};
   gl2_t gl={.vp={8,9,951,1051,1080,1920},.ctx_driver=&kms,
      .video_width=1080,.video_height=1920};
   const struct video_viewport vp = gl.vp;
   struct duo_osd_scope save;
   int prior_vp[4], prior_clip[4];
   memcpy(prior_vp,viewport,sizeof(prior_vp)); memcpy(prior_clip,clip,sizeof(prior_clip));
   unsetenv("BANANA_DUO_OSD_PORTRAIT");
   setenv("BANANA_DUO_OZONE_PORTRAIT_TRIAL","1",1);
   setenv("BANANA_TOP","DSI-1",1);
   setenv("BANANA_BOTTOM","DP-1",1);
   setenv("BANANA_TOP_ROTATION","270",1);
   assert(!gl2_duo_osd_eligible(&gl,1080,1920)); // old Ozone flag is not this feature
   setenv("BANANA_DUO_OSD_PORTRAIT","1",1);
   assert(gl2_duo_osd_eligible(&gl,1080,1920));
   assert(!gl2_duo_osd_eligible(&gl,1920,1080));
   setenv("BANANA_BOTTOM","DSI-2",1);
   assert(!gl2_duo_osd_eligible(&gl,1080,1920)); // SM7750
   setenv("BANANA_BOTTOM","DP-1",1);
   gl.ctx_driver=&wrong;
   assert(!gl2_duo_osd_eligible(&gl,1080,1920));
   gl.ctx_driver=&kms;
   for (unsigned i=0;i<2;++i) {
      test_on=(i==0);
      gl2_duo_osd_begin(&gl,&save);
      assert(!test_on && gl.duo_ozone_active && gl.vp.width==1920 && gl.vp.height==1080);
      assert(!gl2_duo_osd_eligible(&gl,1080,1920)); // never re-enter another UI rotation
      assert(viewport[2]==1080 && viewport[3]==1920);
      check_rect(16,16,272,84);  // state successful, top left
      check_rect(12,995,604,60); // controller detected, bottom left
      check_rect(-45,1018,604,60); // animated reveal partly outside the left edge
      check_rect(4,0,858,1080);  // unfolding scissor
      check_text_baseline();
      glScissor(0,0,1030,40); glEnable(GL_SCISSOR_TEST); // notice layout altered GL state
      gl2_duo_osd_end(&gl,&save);
      assert(!gl.duo_ozone_active && test_on==(i==0));
      assert(!memcmp(&gl.vp,&vp,sizeof(vp)));
      assert(!memcmp(viewport,prior_vp,sizeof(prior_vp)));
      assert(!memcmp(clip,prior_clip,sizeof(prior_clip)));
   }
   return 0;
}
'''


def main():
    source = Path(sys.argv[1]).resolve(strict=True)
    gl = (source / "gfx/drivers/gl2.c").read_text()
    widgets = (source / "gfx/gfx_widgets.c").read_text()
    gen = FIXTURE + "\n".join(function(gl, sig) for sig in
                              ("bool gl2_duo_osd_eligible", "void gl2_duo_osd_begin",
                               "void gl2_duo_osd_end")) + TEST
    with tempfile.TemporaryDirectory(prefix="lite-ra-osd-") as d:
        inp, exe = Path(d)/"test.c", Path(d)/"test"
        inp.write_text(gen)
        subprocess.run([os.environ.get("CC","cc"), "-std=gnu11", "-I"+str(source),
                        "-I"+str(source/"libretro-common/include"), str(inp), "-lm",
                        "-o", str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
    # Guard that the main startup animation widget is still called outside
    # any notice capture; the notice widths never replace video_info dims.
    frame = function(widgets, "void gfx_widgets_frame")
    assert frame.index("widget->frame(data, p_dispwidget)") < frame.index("gl2_duo_osd_begin")
    assert "video_info->width =" not in frame and "video_info->height =" not in frame
    state = function(widgets, "static void banana_state_notice_draw")
    assert state.index("gfx_widgets_flush_text(width, height, font)") < state.index("gl2_duo_osd_begin")
    assert state.index("gfx_widgets_draw_text") < state.index("gl2_duo_osd_end")
    print("PASS controller/state notifications, animated scissor, single game-aligned transform, exact GL restore, Ozone/SM7750 guards")


if __name__ == "__main__":
    main()

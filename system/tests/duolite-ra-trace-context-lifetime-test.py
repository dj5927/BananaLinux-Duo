import subprocess,sys,tempfile
from pathlib import Path
# Exercise the actual common destruction body from the zero-fuzz patched C.
s=Path(sys.argv[1]).read_text();a=s.index('static void gfx_ctx_drm_destroy_resources(');b=s.index('\nstatic void *gfx_ctx_drm_init',a)
assert s.count('gfx_ctx_drm_destroy_resources(drm);')==3
init=s[s.index('banana_menu_drm = drm;'):s.index('video_driver_display_type_set(RARCH_DISPLAY_KMS);')]
for key in ('banana_resume_waiting=false;','banana_resume_next_flip=false;','banana_resume_event_us=0;'):assert key in init
assert 'banana_first_flip_logged=' not in init
header="""
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
typedef struct { unsigned fb_width,fb_height; void *bo,*next_bo; } gfx_ctx_drm_data_t;
static gfx_ctx_drm_data_t *banana_menu_drm;
static bool banana_menu_active,banana_trace_owner,banana_resume_next_flip,banana_resume_waiting;
static uint64_t banana_resume_event_us;
static void *g_drm_mode;
static unsigned g_crtc_id,g_connector_id,step;
static bool owned,pending;
static gfx_ctx_drm_data_t *other;
static void gfx_ctx_drm_wait_flip(gfx_ctx_drm_data_t *drm,bool block)
{
 assert(drm && block && step++==0 && banana_resume_waiting==pending);
 if(owned)assert(!banana_menu_drm && !banana_trace_owner && !banana_menu_active && !banana_resume_next_flip && !banana_resume_event_us);
 else assert(banana_menu_drm==other && banana_trace_owner && banana_resume_next_flip);
}
static void free_drm_resources(gfx_ctx_drm_data_t *drm)
{
 assert(drm && step++==1 && banana_resume_waiting==pending);
 if(owned)assert(!banana_trace_owner && !banana_menu_drm);
}
"""
footer="""
int main(void)
{
 gfx_ctx_drm_data_t a={100,200,&a,&a}, b={1,2,&b,&b};other=&b;
 for(unsigned n=0;n<3;n++)
 {
  step=0;owned=n!=2;pending=n!=0;
  banana_menu_drm=owned?&a:&b;
  banana_menu_active=banana_trace_owner=banana_resume_next_flip=true;
  banana_resume_event_us=123;banana_resume_waiting=pending;
  gfx_ctx_drm_destroy_resources(&a);
  assert(step==2);
  if(owned)assert(!banana_resume_waiting && !banana_menu_drm && !banana_resume_next_flip);
  else assert(banana_resume_waiting && banana_menu_drm==&b && banana_resume_next_flip);
 }
 step=0;gfx_ctx_drm_destroy_resources(NULL);assert(step==0 && banana_menu_drm==&b);
 return 0;
}
"""
with tempfile.TemporaryDirectory() as d:
 t=Path(d);(t/'actual.c').write_text(header+s[a:b]+footer)
 subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror',str(t/'actual.c'),'-o',str(t/'actual')],check=True)
 subprocess.run([str(t/'actual')],check=True)
print('PASS actual common cleanup: pending/no pending/nonowner/null; initialization reset and all 3 callers')

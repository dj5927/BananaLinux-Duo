/* SPDX-License-Identifier: Zlib */
#include "SDL_bananaownerflip.h"
#include <assert.h>
#include <stdio.h>
int main(void) {
  struct banana_test_flip f={0};
  struct drm_event_vblank e={0};
  uint64_t token;int front=0;
  assert(banana_test_flip_next(&f,&token)&&token==1);
  banana_test_flip_submitted(&f,1);
  e.base.type=DRM_EVENT_FLIP_COMPLETE;e.base.length=sizeof e;e.user_data=token;e.crtc_id=42;
  assert(banana_test_flip_event(&e,sizeof e,token,42));
  assert(banana_test_flip_ack(&f,1,&front,1)&&front==1&&!f.pending);
  assert(banana_test_flip_next(&f,&token)&&token==2);banana_test_flip_submitted(&f,1);
  assert(!banana_test_flip_event(&e,sizeof e,token,42)); /* replay */
  e.user_data=token;
  assert(!banana_test_flip_event(&e,sizeof e,token,41)); /* other CRTC */
  assert(!banana_test_flip_event(&e,sizeof e-1,token,42)); /* truncated */
  e.base.length=0;assert(!banana_test_flip_event(&e,sizeof e,token,42));e.base.length=sizeof e;
  e.base.type=0;assert(!banana_test_flip_event(&e,sizeof e,token,42));
  assert(!banana_test_flip_ack(&f,0,&front,0)&&front==1&&f.pending&&f.failed);
  assert(!banana_test_flip_next(&f,&token)); /* timeout: no further buffer write */
  f=(struct banana_test_flip){0};front=0;
  assert(banana_test_flip_next(&f,&token));banana_test_flip_submitted(&f,0);
  assert(!banana_test_flip_next(&f,&token)&&front==0); /* submission refused, preserve front */
  f=(struct banana_test_flip){0};assert(banana_test_flip_next(&f,&token));banana_test_flip_submitted(&f,1);
  assert(!banana_test_flip_next(&f,&token)); /* cannot reuse outstanding buffer */
  f=(struct banana_test_flip){.token=UINT64_MAX};assert(!banana_test_flip_next(&f,&token));
  puts("PASS strict flip actual helper: ordered ack, replay, other CRTC, truncated, timeout, submission failure, pending reuse, token exhaustion");
}

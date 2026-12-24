/* SPDX-License-Identifier: GPL-3.0-or-later
 * GBADS lower owner protocol, separate from FBNeo and from DRM lease.
 * Owner retains DP-1, one producer/one consumer, native XRGB8888 canvas.
 * No paths, GPU handles, DRM calls, or hardware access are carried here.
 */
#ifndef BANANA_GBADS_LOWER_TRANSPORT_H
#define BANANA_GBADS_LOWER_TRANSPORT_H
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>
#define GBADS_LOWER_MAGIC 0x47424c31u
#define GBADS_LOWER_W 1280u
#define GBADS_LOWER_H 960u
#define GBADS_LOWER_PIXELS (GBADS_LOWER_W*GBADS_LOWER_H)
#define GBADS_TOUCH_N 32u
enum { GBADS_FREE, GBADS_WRITING, GBADS_READY, GBADS_READING };
enum { GBADS_DOWN=1, GBADS_UP=2, GBADS_MOVE=3 };
struct gbads_lower_frame {
 uint32_t state,seq,epoch;
 uint32_t pixels[GBADS_LOWER_PIXELS];
};
struct gbads_touch {
 uint32_t epoch,frame,kind,x,y;
};
struct gbads_lower_transport {
 uint32_t magic,version,generation,revoked,paused,epoch,failed,attached;
 uint32_t displayed_seq,displayed_epoch,touch_read,touch_write;
 struct gbads_lower_frame frames[2];
 struct gbads_touch touch[GBADS_TOUCH_N];
};
static inline uint32_t gbads_load(const uint32_t *p){return __atomic_load_n(p,__ATOMIC_ACQUIRE);}
static inline void gbads_store(uint32_t *p,uint32_t x){__atomic_store_n(p,x,__ATOMIC_RELEASE);}
static inline bool gbads_cas(uint32_t *p,uint32_t from,uint32_t to){
 return __atomic_compare_exchange_n(p,&from,to,false,__ATOMIC_ACQ_REL,__ATOMIC_RELAXED);
}
static inline bool gbads_lower_init(struct gbads_lower_transport *t,uint32_t generation){
 if(!t||!generation||!__atomic_always_lock_free(sizeof(uint32_t),0))return false;
 memset(t,0,sizeof *t);t->magic=GBADS_LOWER_MAGIC;t->version=1;t->generation=generation;
 t->paused=1;t->epoch=1;return true;
}
static inline bool gbads_lower_live(const struct gbads_lower_transport *t,uint32_t generation){
 return t&&generation&&t->magic==GBADS_LOWER_MAGIC&&t->version==1&&t->generation==generation&&
  !gbads_load(&t->revoked)&&!gbads_load(&t->failed);
}
static inline uint32_t gbads_lower_epoch(const struct gbads_lower_transport *t,uint32_t generation){
 return gbads_lower_live(t,generation)&&!gbads_load(&t->paused)?gbads_load(&t->epoch):0;
}
static inline bool gbads_lower_attach(struct gbads_lower_transport *t,uint32_t generation){
 return gbads_lower_live(t,generation)&&gbads_cas(&t->attached,0,1);
}
static inline void gbads_lower_revoke(struct gbads_lower_transport *t){if(t)gbads_store(&t->revoked,1);}
static inline void gbads_lower_fail(struct gbads_lower_transport *t){if(t)gbads_store(&t->failed,1);}
static inline void gbads_lower_pause(struct gbads_lower_transport *t,bool pause){
 if(!t||gbads_load(&t->paused)==(uint32_t)pause)return;
 gbads_store(&t->paused,1);
 uint32_t epoch=gbads_load(&t->epoch);
 if(epoch==UINT32_MAX){gbads_lower_revoke(t);return;}
 gbads_store(&t->epoch,epoch+1);
 /* Only reclaim READY; a producer or owner may still hold its own slot. */
 for(unsigned i=0;i<2;i++)(void)gbads_cas(&t->frames[i].state,GBADS_READY,GBADS_FREE);
 if(!pause)gbads_store(&t->paused,0);
}
/* Producer copy: exactly the lower renderer's ARGB8888 1280x960 surface.
 * XRGB ignores alpha. Do not reinterpret arbitrary formats or scale a map. */
static inline bool gbads_lower_publish(struct gbads_lower_transport *t,uint32_t gen,uint32_t seq,
 const void *src,size_t stride,size_t bytes){
 uint32_t ep=gbads_lower_epoch(t,gen);
 const size_t row=GBADS_LOWER_W*4u;
 if(!ep||!seq||!src||!gbads_load(&t->attached)||stride<row||
  stride>(SIZE_MAX-row)/(GBADS_LOWER_H-1u)||bytes<stride*(GBADS_LOWER_H-1u)+row)return false;
 for(unsigned i=0;i<2;i++){
  struct gbads_lower_frame *f=&t->frames[i];
  if(!gbads_cas(&f->state,GBADS_FREE,GBADS_WRITING))continue;
  f->seq=seq;f->epoch=ep;
  for(unsigned y=0;y<GBADS_LOWER_H;y++)memcpy(&f->pixels[y*GBADS_LOWER_W],(const uint8_t*)src+y*stride,row);
  if(gbads_lower_epoch(t,gen)!=ep){gbads_store(&f->state,GBADS_FREE);return false;}
  gbads_store(&f->state,GBADS_READY);return true;
 }
 return false;
}
/* Owner can claim only READY slots; borrowed pixels valid until release.
 * Claim both then discard the older, to bound latency without racing a writer. */
static inline struct gbads_lower_frame *gbads_lower_take(struct gbads_lower_transport *t,uint32_t gen,uint32_t last){
 uint32_t ep=gbads_lower_epoch(t,gen);
 if(!ep)return NULL;
 struct gbads_lower_frame *best=NULL;
 for(unsigned i=0;i<2;i++){
  struct gbads_lower_frame *f=&t->frames[i];
  if(!gbads_cas(&f->state,GBADS_READY,GBADS_READING))continue;
  if(f->epoch!=ep||f->seq<=last||(best&&f->seq<=best->seq)){gbads_store(&f->state,GBADS_FREE);continue;}
  if(best)gbads_store(&best->state,GBADS_FREE);
  best=f;
 }
 if(best&&gbads_lower_epoch(t,gen)!=ep){gbads_store(&best->state,GBADS_FREE);return NULL;}
 return best;
}
static inline void gbads_lower_release(struct gbads_lower_frame *f){
 if(f)(void)gbads_cas(&f->state,GBADS_READING,GBADS_FREE);
}
/* Owner only, after exact lower DRM pageflip completion. Keep pending
 * ticket/epoch in owner private state; never report ioctl acceptance. */
static inline bool gbads_lower_displayed(struct gbads_lower_transport *t,uint32_t gen,uint32_t seq,uint32_t ep){
 if(!seq||!ep||gbads_lower_epoch(t,gen)!=ep||
  (gbads_load(&t->displayed_epoch)==ep&&seq<=gbads_load(&t->displayed_seq)))return false;
 gbads_store(&t->displayed_seq,seq);gbads_store(&t->displayed_epoch,ep);return true;
}
/* Owner sends touch only after a real lower presentation; coordinates are
 * physical lower native pixels, not top/rotated or nominal game coordinates.
 * Sequence never wraps during a session; overflow fails closed, not lost up. */
static inline bool gbads_lower_touch_send(struct gbads_lower_transport *t,uint32_t gen,uint32_t kind,uint32_t x,uint32_t y){
 uint32_t ep=gbads_lower_epoch(t,gen);
 if(!ep||gbads_load(&t->displayed_epoch)!=ep||kind<1||kind>3||x>=GBADS_LOWER_W||y>=GBADS_LOWER_H)return false;
 uint32_t w=gbads_load(&t->touch_write),r=gbads_load(&t->touch_read);
 if(w==UINT32_MAX||r>w||w-r>=GBADS_TOUCH_N){gbads_lower_fail(t);return false;}
 t->touch[w%GBADS_TOUCH_N]=(struct gbads_touch){ep,gbads_load(&t->displayed_seq),kind,x,y};
 gbads_store(&t->touch_write,w+1);return true;
}
/* Owner input gesture policy on every physical contact sample, including
 * pause/hidden states. A contact held across activation or before the
 * first lower flip must lift before it can become a new GBADS DOWN. */
struct gbads_owner_touch_state {uint32_t epoch,x,y;bool down,blocked;};
static inline bool gbads_owner_touch_sample(struct gbads_lower_transport *t,uint32_t gen,
 struct gbads_owner_touch_state *s,bool down,uint32_t x,uint32_t y){
 if(!s||x>=GBADS_LOWER_W||y>=GBADS_LOWER_H)return false;
 uint32_t ep=gbads_lower_epoch(t,gen);
 if(s->epoch!=ep){s->epoch=ep;s->down=false;s->blocked=down;}
 if(!ep||gbads_load(&t->displayed_epoch)!=ep){
  s->blocked=down;s->down=false;return false;
 }
 if(s->blocked){if(!down)s->blocked=false;return false;}
 uint32_t kind=down!=s->down?(down?GBADS_DOWN:GBADS_UP):
  down&&(x!=s->x||y!=s->y)?GBADS_MOVE:0;
 if(!kind)return false;
 if(!gbads_lower_touch_send(t,gen,kind,x,y))return false;
 s->down=down;s->x=x;s->y=y;return true;
}
/* Producer drains stale epochs instead of resetting shared indices. On
 * pause/revoke/failure it must synthesize one local gesture cancel/up. */
static inline bool gbads_lower_touch_take(struct gbads_lower_transport *t,uint32_t gen,struct gbads_touch *out){
 if(!out||!gbads_lower_live(t,gen))return false;
 uint32_t r=gbads_load(&t->touch_read),w=gbads_load(&t->touch_write);
 if(w<r||w-r>GBADS_TOUCH_N){gbads_lower_fail(t);return false;}
 while(r<w){
  struct gbads_touch e=t->touch[r%GBADS_TOUCH_N];gbads_store(&t->touch_read,++r);
  uint32_t ep=gbads_lower_epoch(t,gen);
  if(e.epoch!=ep||!ep)continue;
  if(e.kind<1||e.kind>3||e.x>=GBADS_LOWER_W||e.y>=GBADS_LOWER_H||
   !e.frame||gbads_load(&t->displayed_epoch)!=ep||e.frame>gbads_load(&t->displayed_seq)){
   gbads_lower_fail(t);return false;
  }
  *out=e;return true;
 }
 return false;
}
#endif

/* SPDX-License-Identifier: GPL-3.0-or-later
 * V2 exact top acknowledgement -> private lower owner -> lower acknowledgement.
 * One producer/one consumer. No path or DRM descriptor in the transport.
 */
#ifndef BANANA_FBNEO_DUAL_TRANSPORT_H
#define BANANA_FBNEO_DUAL_TRANSPORT_H
#include "fbneo-dual-picture.h"
#define FBNEO_DUAL_BYTES (1024u*1024u*4u)
enum { FBNEO_SLOT_FREE, FBNEO_SLOT_WRITING, FBNEO_SLOT_READY, FBNEO_SLOT_READING };
struct fbneo_dual_slot {
 uint32_t state,seq,epoch,w,h,bpp,aspect_w,aspect_h;
 uint8_t pixels[FBNEO_DUAL_BYTES];
};
struct fbneo_dual_transport {
 uint32_t magic,version,generation,revoked,paused,epoch,top_seq,top_epoch,displayed_seq,displayed_epoch,producer_failed,producer_paused,producer_pause_serial;
 struct fbneo_dual_slot slot[2];
};
#define FBNEO_DUAL_MAGIC 0x46424431u
static inline uint32_t fbneo_dual_load(const uint32_t *p) { return __atomic_load_n(p,__ATOMIC_ACQUIRE); }
static inline void fbneo_dual_store(uint32_t *p,uint32_t v) { __atomic_store_n(p,v,__ATOMIC_RELEASE); }
static inline bool fbneo_dual_atomic_available(void) { return __atomic_always_lock_free(sizeof(uint32_t),0); }
static inline bool fbneo_dual_init(struct fbneo_dual_transport *t,uint32_t generation)
{
 if(!t||!generation||!fbneo_dual_atomic_available())return false;
 memset(t,0,sizeof *t);t->magic=FBNEO_DUAL_MAGIC;t->version=2;t->generation=generation;t->paused=1;t->epoch=1;return true;
}
static inline bool fbneo_dual_live(const struct fbneo_dual_transport *t,uint32_t generation)
{ return t&&generation&&t->magic==FBNEO_DUAL_MAGIC&&t->version==2&&t->generation==generation&&!fbneo_dual_load(&t->revoked); }
static inline void fbneo_dual_revoke(struct fbneo_dual_transport *t) { if(t)fbneo_dual_store(&t->revoked,1); }
static inline void fbneo_dual_fail(struct fbneo_dual_transport *t) { if(t)fbneo_dual_store(&t->producer_failed,1); }
static inline void fbneo_dual_producer_pause(struct fbneo_dual_transport *t,bool pause)
{
 if(!t||fbneo_dual_load(&t->producer_paused)==(uint32_t)pause)return;
 fbneo_dual_store(&t->producer_paused,pause);
 uint32_t serial=fbneo_dual_load(&t->producer_pause_serial);
 if(serial==UINT32_MAX)fbneo_dual_fail(t);else fbneo_dual_store(&t->producer_pause_serial,serial+1);
}
static inline uint32_t fbneo_dual_epoch(const struct fbneo_dual_transport *t,uint32_t generation)
{
 if(!fbneo_dual_live(t,generation)||fbneo_dual_load(&t->paused)||fbneo_dual_load(&t->producer_failed)||fbneo_dual_load(&t->producer_paused))return 0;
 return fbneo_dual_load(&t->epoch);
}
static inline void fbneo_dual_abort(struct fbneo_dual_slot *s)
{
 if(s){uint32_t writing=FBNEO_SLOT_WRITING;__atomic_compare_exchange_n(&s->state,&writing,FBNEO_SLOT_FREE,false,__ATOMIC_RELEASE,__ATOMIC_RELAXED);}
}
/* Owner only. Existing READING/WRITING slots are never reused here. */
static inline void fbneo_dual_set_paused(struct fbneo_dual_transport *t,bool pause)
{
 if(!t || fbneo_dual_load(&t->paused)==(uint32_t)pause)return;
 fbneo_dual_store(&t->paused,1);
 uint32_t epoch=fbneo_dual_load(&t->epoch);
 if(epoch==UINT32_MAX){fbneo_dual_revoke(t);return;}
 fbneo_dual_store(&t->epoch,epoch+1);
 for(unsigned i=0;i<2;i++){uint32_t ready=FBNEO_SLOT_READY;__atomic_compare_exchange_n(&t->slot[i].state,&ready,FBNEO_SLOT_FREE,false,__ATOMIC_RELEASE,__ATOMIC_RELAXED);}
 if(!pause)fbneo_dual_store(&t->paused,0);
}
static inline bool fbneo_dual_can_reserve(struct fbneo_dual_transport *t,uint32_t generation,uint32_t epoch)
{
 if(!epoch||fbneo_dual_epoch(t,generation)!=epoch)return false;
 uint32_t top=fbneo_dual_load(&t->top_seq);
 return fbneo_dual_load(&t->top_epoch)!=epoch ||
        (fbneo_dual_load(&t->displayed_epoch)==epoch&&fbneo_dual_load(&t->displayed_seq)==top);
}
static inline struct fbneo_dual_slot *fbneo_dual_reserve(struct fbneo_dual_transport *t,uint32_t generation,uint32_t seq,uint32_t epoch,const struct duo_fbneo_frame *f)
{
 struct duo_fbneo_view v;
 if(!fbneo_dual_can_reserve(t,generation,epoch)||!seq||seq<=fbneo_dual_load(&t->top_seq)||!duo_fbneo_fit(f,&v)||f->w>1024||f->h>1024)return NULL;
 for(unsigned i=0;i<2;i++){
  struct fbneo_dual_slot *s=&t->slot[i];uint32_t free_=FBNEO_SLOT_FREE;
  if(!__atomic_compare_exchange_n(&s->state,&free_,FBNEO_SLOT_WRITING,false,__ATOMIC_ACQUIRE,__ATOMIC_RELAXED))continue;
  s->seq=seq;s->epoch=epoch;s->w=f->w;s->h=f->h;s->bpp=f->bpp;s->aspect_w=f->aspect_w;s->aspect_h=f->aspect_h;
  const size_t stride=f->w*f->bpp;for(unsigned y=0;y<f->h;y++)memcpy(s->pixels+y*stride,f->pixels+y*f->stride,stride);
  if(fbneo_dual_epoch(t,generation)==epoch)return s;
  fbneo_dual_abort(s);return NULL;
 }
 return NULL;
}
/* Producer only: call on exact DRM top completion, not accepted ioctl. */
static inline bool fbneo_dual_commit(struct fbneo_dual_transport *t,uint32_t generation,struct fbneo_dual_slot *s,uint32_t seq,uint32_t epoch)
{
 if(!s||!t||(s!=&t->slot[0]&&s!=&t->slot[1])||fbneo_dual_load(&s->state)!=FBNEO_SLOT_WRITING||
    s->seq!=seq||s->epoch!=epoch||!fbneo_dual_can_reserve(t,generation,epoch)||seq<=fbneo_dual_load(&t->top_seq)){
  if(t&&s&&(s==&t->slot[0]||s==&t->slot[1]))fbneo_dual_abort(s);
  return false;
 }
 fbneo_dual_store(&t->top_epoch,epoch);fbneo_dual_store(&t->top_seq,seq);
 fbneo_dual_store(&s->state,FBNEO_SLOT_READY);return true;
}
static inline struct fbneo_dual_slot *fbneo_dual_take(struct fbneo_dual_transport *t,uint32_t generation,uint32_t last_seq,uint32_t epoch,struct duo_fbneo_frame *out)
{
 if(!out||!epoch||fbneo_dual_epoch(t,generation)!=epoch)return NULL;
 for(unsigned i=0;i<2;i++){
  struct fbneo_dual_slot *s=&t->slot[i];uint32_t ready=FBNEO_SLOT_READY;
  if(!__atomic_compare_exchange_n(&s->state,&ready,FBNEO_SLOT_READING,false,__ATOMIC_ACQUIRE,__ATOMIC_RELAXED))continue;
  if(s->epoch==epoch&&s->seq>last_seq&&s->seq==fbneo_dual_load(&t->top_seq)&&epoch==fbneo_dual_load(&t->top_epoch)&&
     s->w<=1024&&s->h<=1024&&(s->bpp==2||s->bpp==4)){
   struct duo_fbneo_frame f={s->pixels,s->w*s->bpp,FBNEO_DUAL_BYTES,s->w,s->h,s->bpp,s->aspect_w,s->aspect_h};struct duo_fbneo_view v;
   if(duo_fbneo_fit(&f,&v)&&fbneo_dual_epoch(t,generation)==epoch){*out=f;return s;}
  }
  fbneo_dual_store(&s->state,FBNEO_SLOT_FREE);
 }
 return NULL;
}
static inline void fbneo_dual_release(struct fbneo_dual_slot *s) { if(s)fbneo_dual_store(&s->state,FBNEO_SLOT_FREE); }
/* Owner only, after the expected exact lower pageflip completion. */
static inline bool fbneo_dual_displayed(struct fbneo_dual_transport *t,uint32_t generation,uint32_t seq,uint32_t epoch)
{
 if(!seq||!epoch||fbneo_dual_epoch(t,generation)!=epoch||seq!=fbneo_dual_load(&t->top_seq)||epoch!=fbneo_dual_load(&t->top_epoch))return false;
 fbneo_dual_store(&t->displayed_seq,seq);fbneo_dual_store(&t->displayed_epoch,epoch);return true;
}
#endif

/* SPDX-License-Identifier: GPL-3.0-or-later
 * The lower owner's private lifecycle. It is NOT registered with
 * BananaUI yet. The real DP-1 flip adapter must supply an exact token.
 * Include with _GNU_SOURCE before libc headers, Linux only.
 */
#ifndef BANANA_GBADS_LOWER_OWNER_H
#define BANANA_GBADS_LOWER_OWNER_H
#include "gbads-lower-transport.h"
#include <sys/syscall.h>
#include <sys/mman.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdlib.h>
#include <stdio.h>
struct gbads_lower_owner {
 struct gbads_lower_transport *transport;
 uint32_t generation,last,staged,staged_epoch,pending,pending_epoch;
 uint64_t token;
 int fd;
 struct gbads_owner_touch_state touch;
};
static inline void gbads_owner_close(struct gbads_lower_owner *o){
 if(!o||!o->transport)return;
 gbads_lower_revoke(o->transport);munmap(o->transport,sizeof *o->transport);close(o->fd);
 memset(o,0,sizeof *o);o->fd=-1;
}
static inline bool gbads_owner_create(struct gbads_lower_owner *o){
 if(!o||o->transport)return false;
 uint32_t gen=0;
 if(syscall(SYS_getrandom,&gen,sizeof gen,0)!=sizeof gen||!gen)return false;
 int raw=(int)syscall(SYS_memfd_create,"banana-gbads-lower",MFD_CLOEXEC|MFD_ALLOW_SEALING);
 if(raw<0)return false;
 int fd=fcntl(raw,F_DUPFD_CLOEXEC,10);close(raw);
 if(fd<0)return false;
 if(ftruncate(fd,sizeof(struct gbads_lower_transport))||
  fcntl(fd,F_ADD_SEALS,F_SEAL_SHRINK|F_SEAL_GROW|F_SEAL_SEAL)){close(fd);return false;}
 void *p=mmap(NULL,sizeof(struct gbads_lower_transport),PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
 if(p==MAP_FAILED){close(fd);return false;}
 struct gbads_lower_transport *t=(struct gbads_lower_transport*)p;
 if(!gbads_lower_init(t,gen)){munmap(p,sizeof *t);close(fd);return false;}
 memset(o,0,sizeof *o);o->transport=t;o->generation=gen;o->fd=fd;return true;
}
/* Called ONLY by the forked child, never by parent or for other launch
 * paths. Does not expose an owner DRM fd. No SCM_RIGHTS or paths. */
static inline bool gbads_owner_child_environment(struct gbads_lower_owner *o){
 unsetenv("BANANA_GBADS_LOWER_FD");unsetenv("BANANA_GBADS_LOWER_GENERATION");
 if(!o||!o->transport||o->fd<3)return false;
 char fd[16],gen[16];snprintf(fd,sizeof fd,"%d",o->fd);snprintf(gen,sizeof gen,"%u",o->generation);
 if(fcntl(o->fd,F_SETFD,0)||setenv("BANANA_GBADS_LOWER_FD",fd,1)||setenv("BANANA_GBADS_LOWER_GENERATION",gen,1)){
  unsetenv("BANANA_GBADS_LOWER_FD");unsetenv("BANANA_GBADS_LOWER_GENERATION");close(o->fd);o->fd=-1;return false;
 }
 return true;
}
static inline bool gbads_owner_set_active(struct gbads_lower_owner *o,bool active){
 if(!o||!o->transport)return false;
 /* A pre-attach owner stays paused. A missing child is not admitted. */
 active=active&&gbads_lower_live(o->transport,o->generation)&&gbads_load(&o->transport->attached);
 gbads_lower_pause(o->transport,!active);
 if(!active)o->staged=o->staged_epoch=0;
 return active;
}
/* One owner-private raster, exact 1280x960 XRGB. No borrower survives
 * this call; never expose shared memory to KMS or scanout. */
static inline uint32_t gbads_owner_take(struct gbads_lower_owner *o,uint32_t *raster,size_t pixels){
 if(!o||!o->transport||!raster||pixels!=GBADS_LOWER_PIXELS||o->pending||o->staged)return 0;
 struct gbads_lower_frame *f=gbads_lower_take(o->transport,o->generation,o->last);
 if(!f)return 0;
 uint32_t seq=f->seq,ep=f->epoch;memcpy(raster,f->pixels,GBADS_LOWER_PIXELS*4u);
 gbads_lower_release(f);
 if(gbads_lower_epoch(o->transport,o->generation)!=ep)return 0;
 o->staged=seq;o->staged_epoch=ep;return seq;
}
/* The real owner records this ONLY for a successfully submitted DP-1
 * pageflip. On failure discard staged, report and retain normal UI. */
static inline bool gbads_owner_submitted(struct gbads_lower_owner *o,uint32_t seq,uint64_t token){
 if(!o||!o->transport||o->pending||!token||!seq||seq!=o->staged||
  o->staged_epoch!=gbads_lower_epoch(o->transport,o->generation))return false;
 o->pending=seq;o->pending_epoch=o->staged_epoch;o->token=token;o->last=seq;
 o->staged=o->staged_epoch=0;return true;
}
static inline void gbads_owner_discard(struct gbads_lower_owner *o){
 if(o)o->staged=o->staged_epoch=0;
}
/* The real owner calls this only from its lower pageflip completion
 * dispatcher. A wrong token cannot consume the pending exact ticket. */
static inline bool gbads_owner_ack(struct gbads_lower_owner *o,uint64_t token){
 if(!o||!o->transport||!o->pending||!token||token!=o->token)return false;
 uint32_t seq=o->pending,ep=o->pending_epoch;o->pending=o->pending_epoch=0;o->token=0;
 return gbads_lower_displayed(o->transport,o->generation,seq,ep);
}
static inline bool gbads_owner_touch(struct gbads_lower_owner *o,bool down,uint32_t x,uint32_t y){
 return o&&o->transport&&gbads_owner_touch_sample(o->transport,o->generation,&o->touch,down,x,y);
}
#endif

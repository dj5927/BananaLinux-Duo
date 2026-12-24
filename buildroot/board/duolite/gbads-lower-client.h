/* SPDX-License-Identifier: GPL-3.0-or-later
 * Dormant GBADS SDL2 client for lower transport. One exact inherited,
 * sealed-size memfd, never a pathname or DRM handle. Linux only.
 */
#ifndef BANANA_GBADS_LOWER_CLIENT_H
#define BANANA_GBADS_LOWER_CLIENT_H
#include "gbads-lower-transport.h"
#include <SDL.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdlib.h>
#include <limits.h>
struct gbads_lower_client {
 struct gbads_lower_transport *transport;
 uint32_t generation,sequence,present_epoch,touch_epoch,x,y;
 int fd;
 bool dirty,down;
};
static inline uint32_t gbads_parse_uint(const char *s){
 if(!s||*s<'1'||*s>'9')return 0;
 uint32_t n=0;for(;*s>='0'&&*s<='9';s++){
  unsigned d=(unsigned)(*s-'0');if(n>(UINT32_MAX-d)/10)return 0;n=n*10+d;
 }
 return *s?0:n;
}
static inline bool gbads_client_attach_fd(struct gbads_lower_client *c,int fd,uint32_t generation){
 if(!c||fd<3||!generation||c->transport)return false;
 struct stat s;
 const int seals=fcntl(fd,F_GET_SEALS);
 if(fstat(fd,&s)||!S_ISREG(s.st_mode)||s.st_size!=sizeof(struct gbads_lower_transport)||
    seals<0||(seals&(F_SEAL_SEAL|F_SEAL_GROW|F_SEAL_SHRINK))!=(F_SEAL_SEAL|F_SEAL_GROW|F_SEAL_SHRINK))return false;
 int owned=fcntl(fd,F_DUPFD_CLOEXEC,3);if(owned<0)return false;
 void *p=mmap(NULL,sizeof(struct gbads_lower_transport),PROT_READ|PROT_WRITE,MAP_SHARED,owned,0);
 if(p==MAP_FAILED){close(owned);return false;}
 struct gbads_lower_transport *t=(struct gbads_lower_transport*)p;
 if(!gbads_lower_attach(t,generation)){munmap(p,sizeof *t);close(owned);return false;}
 memset(c,0,sizeof *c);c->transport=t;c->generation=generation;c->fd=owned;c->dirty=true;
 return true;
}
static inline bool gbads_client_attach(struct gbads_lower_client *c){
 uint32_t fd=gbads_parse_uint(getenv("BANANA_GBADS_LOWER_FD"));
 uint32_t gen=gbads_parse_uint(getenv("BANANA_GBADS_LOWER_GENERATION"));
 uint32_t drm=gbads_parse_uint(getenv("BANANA_DRM_LEASE_FD"));
 if(fd>INT_MAX||fd==drm||!gbads_client_attach_fd(c,(int)fd,gen))return false;
 close((int)fd);unsetenv("BANANA_GBADS_LOWER_FD");unsetenv("BANANA_GBADS_LOWER_GENERATION");return true;
}
static inline void gbads_client_close(struct gbads_lower_client *c){
 if(!c||!c->transport)return;
 gbads_lower_revoke(c->transport);munmap(c->transport,sizeof *c->transport);close(c->fd);
 memset(c,0,sizeof *c);c->fd=-1;
}
/* No SDL video conversion, only the exact existing ARGB8888 software
 * lower renderer. A busy owner never blocks SDL or copies to a live FB. */
static inline bool gbads_client_present(struct gbads_lower_client *c,SDL_Surface *s,bool changed){
 if(!c||!c->transport||!gbads_lower_live(c->transport,c->generation))return false;
 const uint32_t ep=gbads_lower_epoch(c->transport,c->generation);
 c->dirty|=changed||c->present_epoch!=ep;
 if(!c->dirty)return true;
 if(!s||!s->format||s->format->format!=SDL_PIXELFORMAT_ARGB8888||s->w!=GBADS_LOWER_W||
  s->h!=GBADS_LOWER_H||s->pitch<(int)(GBADS_LOWER_W*4u)||!s->pixels||SDL_MUSTLOCK(s)||
  c->sequence==UINT32_MAX){gbads_lower_fail(c->transport);return false;}
 if(gbads_lower_publish(c->transport,c->generation,c->sequence+1,s->pixels,(size_t)s->pitch,(size_t)s->pitch*s->h)){
  c->sequence++;c->present_epoch=ep;c->dirty=false;
 }
 return gbads_lower_live(c->transport,c->generation);
}
/* One synthetic UP when a previously delivered gesture's epoch dies.
 * No MOVE/UP without DOWN, no duplicate DOWN. Call before SDL event poll. */
static inline bool gbads_client_touch(struct gbads_lower_client *c,struct gbads_touch *e){
 if(!c||!c->transport||!e)return false;
 uint32_t ep=gbads_lower_epoch(c->transport,c->generation);
 if(c->down&&c->touch_epoch!=ep){
  *e=(struct gbads_touch){c->touch_epoch,0,GBADS_UP,c->x,c->y};c->down=false;return true;
 }
 while(gbads_lower_touch_take(c->transport,c->generation,e)){
  if(e->kind==GBADS_DOWN){if(c->down)continue;c->down=true;c->touch_epoch=e->epoch;}
  else if(!c->down)continue;
  if(e->kind==GBADS_UP)c->down=false;
  c->x=e->x;c->y=e->y;return true;
 }
 return false;
}
#endif

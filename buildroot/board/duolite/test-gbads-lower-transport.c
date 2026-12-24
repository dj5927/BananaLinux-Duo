#define _GNU_SOURCE
#include "gbads-lower-client.h"
#include "gbads-lower-owner.h"
#include <assert.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <stdio.h>
#include <errno.h>
static struct gbads_lower_transport *make(int *fd,uint32_t gen){
 *fd=syscall(SYS_memfd_create,"gbads-test",MFD_ALLOW_SEALING|MFD_CLOEXEC);assert(*fd>=0);
 assert(!ftruncate(*fd,sizeof(struct gbads_lower_transport)));
 assert(!fcntl(*fd,F_ADD_SEALS,F_SEAL_SHRINK|F_SEAL_GROW|F_SEAL_SEAL));
 void *p=mmap(NULL,sizeof(struct gbads_lower_transport),PROT_READ|PROT_WRITE,MAP_SHARED,*fd,0);
 assert(p!=MAP_FAILED);assert(gbads_lower_init(p,gen));return p;
}
static void send1(int fd){assert(write(fd,"x",1)==1);}
static void recv1(int fd){char c;assert(read(fd,&c,1)==1&&c=='x');}
int main(void){
 int fd,p[2],q[2];const uint32_t gen=1901;
 struct gbads_lower_transport *t=make(&fd,gen);
 assert(!pipe(p)&&!pipe(q));
 pid_t pid=fork();assert(pid>=0);
 if(!pid){
  close(p[0]);close(q[1]);
  struct gbads_lower_client c={0};struct gbads_touch e;
  assert(!gbads_client_attach_fd(&c,fd,gen+1));assert(gbads_client_attach_fd(&c,fd,gen));
  struct gbads_lower_client dup={0};assert(!gbads_client_attach_fd(&dup,fd,gen));
  SDL_Surface *s=SDL_CreateRGBSurfaceWithFormat(0,GBADS_LOWER_W,GBADS_LOWER_H,32,SDL_PIXELFORMAT_ARGB8888);
  assert(s);assert(!SDL_FillRect(s,NULL,0xff102030));send1(p[1]);recv1(q[0]);
  assert(gbads_client_present(&c,s,true));assert(c.sequence==1);
  assert(!SDL_FillRect(s,NULL,0xff405060));assert(gbads_client_present(&c,s,true));assert(c.sequence==2);
  assert(!SDL_FillRect(s,NULL,0xff708090));assert(gbads_client_present(&c,s,true));assert(c.sequence==2&&c.dirty);
  send1(p[1]);recv1(q[0]);
  assert(gbads_client_present(&c,s,false));assert(c.sequence==3&&!c.dirty);
  assert(gbads_client_touch(&c,&e)&&e.kind==GBADS_DOWN&&e.x==1279&&e.y==959);
  assert(gbads_client_touch(&c,&e)&&e.kind==GBADS_MOVE&&e.x==5);
  assert(!gbads_client_touch(&c,&e));
  send1(p[1]);recv1(q[0]);
  assert(gbads_client_touch(&c,&e)&&e.kind==GBADS_UP&&e.x==5);assert(!gbads_client_touch(&c,&e));
  SDL_FreeSurface(s);gbads_client_close(&c);send1(p[1]);_exit(0);
 }
 close(p[1]);close(q[0]);recv1(p[0]);gbads_lower_pause(t,false);
 assert(!gbads_lower_touch_send(t,gen,GBADS_DOWN,0,0));send1(q[1]);recv1(p[0]);
 struct gbads_lower_frame *f=gbads_lower_take(t,gen,0);
 assert(f&&f->seq==2&&f->pixels[0]==0xff405060&&f->pixels[GBADS_LOWER_PIXELS-1]==0xff405060);
 uint32_t e=f->epoch,seq=f->seq;gbads_lower_release(f);
 assert(!gbads_lower_touch_send(t,gen,GBADS_DOWN,1,1)); /* accepted is not displayed */
 assert(gbads_lower_displayed(t,gen,seq,e));assert(!gbads_lower_displayed(t,gen,seq,e));
 assert(!gbads_lower_touch_send(t,gen,GBADS_DOWN,1280,0));
 assert(gbads_lower_touch_send(t,gen,GBADS_DOWN,1279,959));
 assert(gbads_lower_touch_send(t,gen,GBADS_MOVE,5,6));send1(q[1]);recv1(p[0]);
 f=gbads_lower_take(t,gen,seq);assert(f&&f->seq==3&&f->pixels[0]==0xff708090);
 gbads_lower_pause(t,true);assert(!gbads_lower_displayed(t,gen,f->seq,e));
 gbads_lower_release(f);send1(q[1]);recv1(p[0]);int st;assert(waitpid(pid,&st,0)==pid&&WIFEXITED(st)&&WEXITSTATUS(st)==0);
 assert(!gbads_lower_live(t,gen));munmap(t,sizeof *t);close(fd);
 t=make(&fd,gen);gbads_lower_pause(t,false);e=gbads_lower_epoch(t,gen);
 assert(gbads_lower_displayed(t,gen,1,e));
 struct gbads_owner_touch_state owner={0};struct gbads_touch ev;
 assert(!gbads_owner_touch_sample(t,gen,&owner,true,1,1));
 assert(!gbads_owner_touch_sample(t,gen,&owner,false,1,1));
 assert(gbads_owner_touch_sample(t,gen,&owner,true,1,1));
 assert(gbads_lower_touch_take(t,gen,&ev)&&ev.kind==GBADS_DOWN);
 gbads_lower_pause(t,true);
 assert(!gbads_owner_touch_sample(t,gen,&owner,true,1,1));
 gbads_lower_pause(t,false);e=gbads_lower_epoch(t,gen);
 assert(gbads_lower_displayed(t,gen,2,e));
 assert(!gbads_owner_touch_sample(t,gen,&owner,true,1,1));
 assert(!gbads_owner_touch_sample(t,gen,&owner,false,1,1));
 assert(gbads_owner_touch_sample(t,gen,&owner,true,2,2));
 assert(gbads_lower_touch_take(t,gen,&ev)&&ev.kind==GBADS_DOWN);
 for(unsigned i=0;i<GBADS_TOUCH_N;i++)assert(gbads_lower_touch_send(t,gen,GBADS_MOVE,0,0));
 assert(!gbads_lower_touch_send(t,gen,GBADS_UP,0,0)&&!gbads_lower_live(t,gen));
 munmap(t,sizeof *t);close(fd);
 struct gbads_lower_owner o={0};struct gbads_lower_client c={0};
 assert(gbads_owner_create(&o));assert(!gbads_owner_set_active(&o,true));
 assert(gbads_client_attach_fd(&c,o.fd,o.generation));assert(gbads_owner_set_active(&o,true));
 SDL_Surface *surface=SDL_CreateRGBSurfaceWithFormat(0,1280,960,32,SDL_PIXELFORMAT_ARGB8888);assert(surface);
 uint32_t *raster=malloc(GBADS_LOWER_PIXELS*4u);assert(raster);
 assert(gbads_client_present(&c,surface,true));assert(gbads_owner_take(&o,raster,GBADS_LOWER_PIXELS)==1);
 assert(gbads_owner_submitted(&o,1,100));assert(!gbads_owner_ack(&o,101)&&o.pending==1);
 assert(!gbads_owner_touch(&o,true,1,1));assert(gbads_owner_ack(&o,100));
 assert(!gbads_owner_touch(&o,true,1,1));assert(!gbads_owner_touch(&o,false,1,1));
 assert(gbads_owner_touch(&o,true,1,1));assert(gbads_client_touch(&c,&ev)&&ev.kind==GBADS_DOWN);
 assert(gbads_client_present(&c,surface,true));assert(gbads_owner_take(&o,raster,GBADS_LOWER_PIXELS)==2);
 assert(gbads_owner_submitted(&o,2,200));assert(!gbads_owner_set_active(&o,false));
 assert(!gbads_owner_ack(&o,200));assert(gbads_client_touch(&c,&ev)&&ev.kind==GBADS_UP);
 assert(gbads_owner_set_active(&o,true));assert(gbads_client_present(&c,surface,false)&&c.sequence==3);
 assert(gbads_owner_take(&o,raster,GBADS_LOWER_PIXELS)==3);
 gbads_owner_discard(&o);assert(!o.staged);free(raster);SDL_FreeSurface(surface);gbads_client_close(&c);gbads_owner_close(&o);
 assert(!gbads_parse_uint("0")&&!gbads_parse_uint("01")&&!gbads_parse_uint("4294967296")&&!gbads_parse_uint("3;")&&gbads_parse_uint("4294967295")==UINT32_MAX);
 puts("GBADS lower owner: real sealed memfd/fork + SDL2 ARGB surface, latest frame, blocked-before-ack touch, pause cancel, stale ack/revoke/overflow PASS");
}

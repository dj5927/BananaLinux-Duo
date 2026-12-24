/* SPDX-License-Identifier: GPL-3.0-or-later */
#define _GNU_SOURCE
#include "fbneo-dual-transport.h"
#include <assert.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdio.h>
int main(void)
{
 int fd=memfd_create("fbneo-test-only",MFD_ALLOW_SEALING|MFD_CLOEXEC);assert(fd>=0);
 assert(!ftruncate(fd,sizeof(struct fbneo_dual_transport)));
 assert(fcntl(fd,F_ADD_SEALS,F_SEAL_GROW|F_SEAL_SHRINK|F_SEAL_SEAL)==0);
 struct fbneo_dual_transport *t=mmap(NULL,sizeof *t,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);assert(t!=MAP_FAILED);
 assert(fbneo_dual_init(t,21));assert(!fbneo_dual_live(t,22));
 uint16_t pix[128]={0};struct duo_fbneo_frame frame={(uint8_t*)pix,16,sizeof pix,8,16,2,1,2},out;
 assert(!fbneo_dual_epoch(t,21)&&!fbneo_dual_reserve(t,21,1,1,&frame));
 fbneo_dual_set_paused(t,false);uint32_t epoch=fbneo_dual_epoch(t,21);assert(epoch==2);
 pid_t pid=fork();assert(pid>=0);
 if(!pid) {
  pix[0]=1234;
  struct fbneo_dual_slot *s=fbneo_dual_reserve(t,21,1,epoch,&frame);assert(s);
  assert(!fbneo_dual_take(t,21,0,epoch,&out)); /* no accepted top event yet */
  assert(fbneo_dual_commit(t,21,s,1,epoch));
  assert(!fbneo_dual_reserve(t,21,2,epoch,&frame)); /* no displayed lower ACK */
  _exit(0);
 }
 int status;assert(waitpid(pid,&status,0)==pid&&status==0);
 struct fbneo_dual_slot *s=fbneo_dual_take(t,21,0,epoch,&out);assert(s&&s->seq==1);
 uint16_t v;memcpy(&v,out.pixels,2);assert(v==1234);
 assert(!fbneo_dual_reserve(t,21,2,epoch,&frame));
 assert(!fbneo_dual_displayed(t,21,9,epoch));
 fbneo_dual_release(s);assert(!fbneo_dual_can_reserve(t,21,epoch));
 assert(fbneo_dual_displayed(t,21,1,epoch));
 s=fbneo_dual_reserve(t,21,2,epoch,&frame);assert(s);
 fbneo_dual_set_paused(t,true);assert(!fbneo_dual_commit(t,21,s,2,epoch));
 fbneo_dual_set_paused(t,false);uint32_t next=fbneo_dual_epoch(t,21);assert(next!=epoch);
 assert(!fbneo_dual_displayed(t,21,2,epoch));assert(!fbneo_dual_reserve(t,22,3,next,&frame));
 s=fbneo_dual_reserve(t,21,3,next,&frame);assert(s&&fbneo_dual_commit(t,21,s,3,next));
 fbneo_dual_producer_pause(t,true);assert(!fbneo_dual_epoch(t,21));assert(!fbneo_dual_take(t,21,1,next,&out));
 fbneo_dual_producer_pause(t,false);assert(fbneo_dual_load(&t->producer_pause_serial)==2);
 fbneo_dual_set_paused(t,true);fbneo_dual_set_paused(t,false);next=fbneo_dual_epoch(t,21);
 assert(!fbneo_dual_take(t,21,1,next,&out));
 assert(!fbneo_dual_reserve(t,21,1,next,&frame)); /* stale sequence */
 s=fbneo_dual_reserve(t,21,4,next,&frame);assert(s);
 fbneo_dual_revoke(t);assert(!fbneo_dual_commit(t,21,s,4,next));assert(!fbneo_dual_take(t,21,1,next,&out));
 munmap(t,sizeof *t);close(fd);puts("PASS: sealed anonymous fork transport; top ack, lower ack, generation/epoch, stale/menu/revoke exact");
}

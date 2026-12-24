// SPDX-License-Identifier: GPL-3.0-or-later
#include "duo-fbneo-owner.h"
#include <cassert>
#include <sys/wait.h>
#include <cstdio>
using namespace banana;
int main(){
 DuoFbneoOwner owner;assert(!owner.qualified()); // no marker in test host
 assert(owner.create()&&owner.allocated()&&!owner.active());int pipefd[2];assert(!pipe(pipefd));
 pid_t p=fork();assert(p>=0);
 if(!p){
  close(pipefd[1]);owner.childEnvironment();
  int fd=atoi(getenv(DuoFbneoOwner::fdEnv));uint32_t gen=strtoul(getenv(DuoFbneoOwner::genEnv),nullptr,10);
  assert(fd>=10&&gen);struct stat st{};assert(!fstat(fd,&st)&&st.st_size==sizeof(fbneo_dual_transport));
  assert((fcntl(fd,F_GET_SEALS)&(F_SEAL_GROW|F_SEAL_SHRINK|F_SEAL_SEAL))==(F_SEAL_GROW|F_SEAL_SHRINK|F_SEAL_SEAL));
  assert(!(fcntl(fd,F_GETFD)&FD_CLOEXEC));auto* t=(fbneo_dual_transport*)mmap(nullptr,sizeof(fbneo_dual_transport),PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
  assert(t!=MAP_FAILED&&fbneo_dual_live(t,gen));
  char c;assert(read(pipefd[0],&c,1)==1);uint32_t epoch=fbneo_dual_epoch(t,gen);assert(epoch);
  uint16_t pix[128];for(auto& val:pix)val=0xf800;
  duo_fbneo_frame frame={(uint8_t*)pix,16,sizeof pix,8,16,2,1,2};
  auto* s=fbneo_dual_reserve(t,gen,1,epoch,&frame);assert(s&&fbneo_dual_commit(t,gen,s,1,epoch));_exit(0);
 }
 close(pipefd[0]); assert(owner.take()==0);assert(owner.setActive(true));assert(write(pipefd[1],"x",1)==1);close(pipefd[1]);
 int st=0;assert(waitpid(p,&st,0)==p&&st==0);
 auto seq=owner.take();assert(seq==1&&owner.raster()[480*1280+640]==0xffff0000);owner.submitted(seq,1);
 assert(!owner.acknowledged(2)&&!owner.videoVisible());
 assert(owner.acknowledged(1)&&owner.videoVisible());
 assert(owner.setActive(false)&&!owner.videoVisible()&&!owner.take());owner.revoke();assert(!owner.allocated());
 puts("PASS actual owner memfd fork, exact rendered lower pixels, wrong ACK, menu pause/revoke");
}

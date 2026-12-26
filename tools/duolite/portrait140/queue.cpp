// SPDX-License-Identifier: GPL-3.0-or-later
#include <cassert>
#include <cstdio>
#include <sys/wait.h>
#include "duo-fbneo-owner.h"

int main(){
    banana::DuoFbneoOwner owner;
    assert(owner.create() && owner.setActive(true));
    pid_t pid=fork();
    assert(pid>=0);
    if(!pid){
        owner.childEnvironment();
        auto gen=uint32_t(strtoul(getenv(owner.genEnv),nullptr,10));
        int fd=atoi(getenv(owner.fdEnv));
        assert(fd>=10 && !(fcntl(fd,F_GETFD)&FD_CLOEXEC));
        auto *t=(fbneo_dual_transport*)mmap(nullptr,sizeof(fbneo_dual_transport),
                   PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
        assert(t!=MAP_FAILED && fbneo_dual_live(t,gen));
        auto epoch=fbneo_dual_epoch(t,gen);
        uint32_t pix[128];
        for(auto &p:pix)p=0xff44aa22;
        duo_fbneo_frame frame={(uint8_t*)pix,32,sizeof pix,8,16,4,1,2};
        auto *slot=fbneo_dual_reserve(t,gen,1,epoch,&frame);
        assert(slot && fbneo_dual_commit(t,gen,slot,1,epoch));
        assert(!fbneo_dual_can_reserve(t,gen,epoch));
        _exit(0);
    }
    int status;
    assert(waitpid(pid,&status,0)==pid && status==0);
    assert(owner.take()==1);
    assert((owner.raster()[480*1280+640]&0xffffff)==0x44aa22);
    owner.submitted(1,10);
    assert(!owner.acknowledged(2) && !owner.videoVisible());
    assert(owner.acknowledged(1) && owner.videoVisible());
    assert(owner.setActive(false) && !owner.videoVisible() && !owner.take());
    owner.revoke();
    assert(!owner.allocated());
    puts("PASS UI queue, lower frame, acknowledgement, menu and teardown");
}

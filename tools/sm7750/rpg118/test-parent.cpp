// Exercise both production headers with a private /run, no emulator or ROM.
#include "banana_duolite_parent.h"
#include "duo-easyrpg-owner.h"
#include <cassert>
#include <grp.h>
#include <cstdio>
int main(int argc,char **argv) {
    assert(argc==2 && !chroot(argv[1]) && !chdir("/"));
    assert(!setgroups(0,nullptr) && !setgid(1000) && !setuid(1000));
    const auto pid=getpid();
    const std::string name="/run/banana/rpg-pause-"+std::to_string(pid);
    const char* path=name.c_str();
    setenv("BANANA_SA_PAUSE_FILE",path,1);
    setenv("BANANA_SYSTEM","easyrpg",1);
    setenv("BANANA_DUO_EASYRPG_SESSION","duolite-easyrpg-owner-v1",1);
    assert(!banana_sa::DuoParent().enabled());
    setenv("BANANA_DUO_EASYRPG_SESSION","sm7750-easyrpg-owner-v1",1);
    banana_sa::DuoParent p;
    assert(p.enabled()&&!p.paused());
    using banana::duo_easyrpg::acknowledged;
    for(int i=0;i<100;++i) {
        int fd=open(path,O_CREAT|O_EXCL|O_WRONLY,0600);
        assert(fd>=0&&!close(fd));
        assert(p.paused()&&p.acknowledge(true)&&acknowledged(pid,true,1000));
        assert(!acknowledged(pid,true)&&!acknowledged(pid,false,1000));
        assert(!unlink(path)&&!p.paused());
        assert(p.acknowledge(false)&&acknowledged(pid,false,1000));
        assert(!acknowledged(pid,true,1000));
    }
    assert(!symlink((name+".ack").c_str(),path)&&!p.paused());
    assert(!chmod((name+".ack").c_str(),0666)&&!acknowledged(pid,false,1000));
    puts("PASS 100 pause/resume cycles, wrong owner, stale state, symlink and mode rejection");
}

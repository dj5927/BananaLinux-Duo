#include "banana_duolite_parent.h"
#include <cassert>
#include <cstdio>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
int main(int argc,char**argv) {
    assert(argc==2);
    using namespace banana_sa;
    std::string fixture=std::string(argv[1])+"/pause";
    assert(duo_pause_path("/run/banana/rpg-pause-123",123));
    assert(!duo_pause_path("/run/banana/rpg-pause-123",124));
    assert(!duo_pause_path("/run/banana/../rpg-pause-123",123));
    assert(!duo_pause_path(nullptr,123));
    assert(!duo_pause_file(fixture.c_str(),getuid()));
    int fd=open(fixture.c_str(),O_CREAT|O_EXCL|O_WRONLY,0600);assert(fd>=0);close(fd);
    assert(duo_pause_file(fixture.c_str(),getuid()));
    assert(duo_pause_file(fixture.c_str(),getuid())); // repeated marker is idempotent
    assert(!chmod(fixture.c_str(),0644));
    assert(!duo_pause_file(fixture.c_str(),getuid()));
    assert(!unlink(fixture.c_str()));
    assert(!symlink("/dev/null",fixture.c_str()));
    assert(!duo_pause_file(fixture.c_str(),getuid()));
    assert(!unlink(fixture.c_str()));
    fd=open(fixture.c_str(),O_CREAT|O_EXCL|O_WRONLY,0600);assert(fd>=0);assert(write(fd,"x",1)==1);close(fd);
    assert(!duo_pause_file(fixture.c_str(),getuid()));
    assert(!unlink(fixture.c_str()));
    setenv("BANANA_SYSTEM","easyrpg",1);
    const auto path="/run/banana/rpg-pause-"+std::to_string(getpid());
    setenv("BANANA_SA_PAUSE_FILE",path.c_str(),1);
    unsetenv("BANANA_DUO_EASYRPG_SESSION");
    assert(!DuoParent().enabled());
    setenv("BANANA_DUO_EASYRPG_SESSION","duolite-easyrpg-owner-v1",1);
    assert(DuoParent().enabled());
    setenv("BANANA_SYSTEM","mkxp",1);
    assert(!DuoParent().enabled());
    puts("PASS exact parent marker identity, presence/release, strict mode, links, content, and system/session gates");
}

// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <string>
#include <unistd.h>
#include <fcntl.h>
#include <sys/stat.h>

namespace dc_menu {
struct Commands {
    int fd=-1;
    std::string line;
    bool discard=false, pending=false;
    bool poll() {
        if(pending) return true;
        char buf[128];
        const auto n=read(fd,buf,sizeof(buf));
        for(ssize_t i=0;i<n;++i) {
            if(buf[i]=='\n') {
                pending|=!discard && line=="QUIT";
                line.clear();
                discard=false;
            } else if(line.size()<4) line.push_back(buf[i]);
            else discard=true;
        }
        return pending;
    }
};
inline Uint32 SDLCALL tick(Uint32 delay,void *opaque) {
    auto *cmd=static_cast<Commands*>(opaque);
    if(cmd->poll()) {
        SDL_Event ev{};
        ev.type=SDL_QUIT;
        if(SDL_PushEvent(&ev)==1) return 0;
    }
    return delay;
}
inline bool start() {
    static Commands cmd;
    cmd.fd=open("/run/banana/retroarch.cmd",O_RDONLY|O_NONBLOCK|O_CLOEXEC|O_NOFOLLOW);
    struct stat st{};
    if(cmd.fd<0 || fstat(cmd.fd,&st) || !S_ISFIFO(st.st_mode) || st.st_uid!=1000 ||
       (st.st_mode&0077) || !SDL_AddTimer(25,tick,&cmd)) return false;
    std::string path="/run/banana/mkxp-status-"+std::to_string(getpid());
    if(!banana_env("BANANA_EASY_STATUS_FILE",path.c_str())) return false;
    const auto temp=path+".new";
    int out=open(temp.c_str(),O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW,0600);
    if(out<0) return false;
    constexpr char msg[]="running\nFlycast\nBANANA_SA_CAPS_V1:quit\n";
    bool ok=write(out,msg,sizeof(msg)-1)==ssize_t(sizeof(msg)-1);
    if(close(out)!=0 || !ok || rename(temp.c_str(),path.c_str())) {
        unlink(temp.c_str());
        return false;
    }
    return true;
}
}

#pragma once
#include <cstring>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <string_view>
#include <string>
namespace banana::duo_easyrpg {
inline constexpr char signature[]="duolite-easyrpg-owner-v1";
inline constexpr char route[]="/usr/libexec/banana/run-rpg-duolite easyrpg %ROM%";
inline bool exactRoute(std::string_view r) {return r==route;}
inline bool acknowledged(pid_t pid,bool paused) {
    if(pid<2)return false;
    const std::string path="/run/banana/rpg-pause-"+std::to_string(pid)+".ack";
    const char* expected=paused?"paused\n":"running\n";
    const size_t n=std::strlen(expected);
    int f=open(path.c_str(),O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
    if(f<0)return false;
    struct stat s{};char bytes[16]={};
    bool ok=!fstat(f,&s)&&S_ISREG(s.st_mode)&&s.st_uid==0&&(s.st_mode&0777)==0600&&
        s.st_size==static_cast<off_t>(n)&&read(f,bytes,sizeof bytes)==static_cast<ssize_t>(n)&&!memcmp(bytes,expected,n);
    close(f);return ok;
}
inline bool qualified() {
    constexpr char path[]="/etc/banana/duolite-easyrpg-owner-qualified";
    constexpr char marker[]="duolite-easyrpg-owner-v1\n";
    int f=open(path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
    if(f<0)return false;
    struct stat s{};struct statvfs v{};char bytes[sizeof marker]={};
    const bool ok=!fstat(f,&s)&&S_ISREG(s.st_mode)&&s.st_uid==0&&!(s.st_mode&022)&&
        !fstatvfs(f,&v)&&(v.f_flag&ST_RDONLY)&&s.st_size==sizeof marker-1&&
        read(f,bytes,sizeof bytes)==sizeof marker-1&&!memcmp(bytes,marker,sizeof marker-1);
    close(f);return ok;
}
}

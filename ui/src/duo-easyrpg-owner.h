#pragma once
#include <cstring>
#include <cerrno>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <string_view>
#include <string>
namespace banana::duo_easyrpg {
inline constexpr char signature[]="duolite-easyrpg-owner-v1";
inline constexpr char test_signature[]="duolite-easyrpg-owner-test-v1";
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
// Exact immutable owner-local test root, not a physical qualification receipt.
inline bool ownerTestMarker(const char* path,const char* expected) {
    const auto n=std::strlen(expected);
    int f=open(path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
    if(f<0)return false;
    struct stat s{};struct statvfs v{};char bytes[128]{};
    const bool ok=n<sizeof bytes&&!fstat(f,&s)&&S_ISREG(s.st_mode)&&
        s.st_uid==0&&s.st_gid==0&&(s.st_mode&0777)==0644&&
        !fstatvfs(f,&v)&&(v.f_flag&ST_RDONLY)&&s.st_size==static_cast<off_t>(n)&&
        read(f,bytes,sizeof bytes)==static_cast<ssize_t>(n)&&!memcmp(bytes,expected,n);
    close(f);return ok;
}
inline bool ownerTest() {
    struct stat s{};
    if(lstat("/etc/banana/update-enabled",&s)==0||errno!=ENOENT)return false;
    return ownerTestMarker("/etc/banana/owner-local-test-only","duolite-owner-local-sd-test-not-ota-v1.0\n")&&
        ownerTestMarker("/etc/banana/duolite-owner-sa-test","duolite-owner-sa-test-v1\nbananads\neasyrpg\n");
}
inline const char* session() {
    if(qualified())return signature;
    if(ownerTest())return test_signature;
    return nullptr;
}

}

// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
// Private Lite diagnostic only. The original compile witness is unchanged.
#include <atomic>
#include <cerrno>
#include <climits>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fcntl.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <unistd.h>
#include <SDL2/SDL.h>

namespace banana_pirry_owner {
static std::atomic<bool> failed{false};
static std::atomic<bool> active{false};
static std::atomic<bool> ready{false};
inline bool exact_env(const char* name,const char* expected) {
    const char* v=getenv(name);return v&&!strcmp(v,expected);
}
inline bool marker(const char* path,const char* expected) {
    size_t n=strlen(expected);char b[128]{};
    int fd=open(path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
    if(fd<0)return false;
    struct stat s{};struct statvfs v{};
    bool ok=n<sizeof b&&!fstat(fd,&s)&&S_ISREG(s.st_mode)&&s.st_uid==0&&s.st_gid==0&&
        (s.st_mode&0777)==0644&&!fstatvfs(fd,&v)&&(v.f_flag&ST_RDONLY)&&
        s.st_size==static_cast<off_t>(n)&&read(fd,b,sizeof b)==static_cast<ssize_t>(n)&&!memcmp(b,expected,n);
    close(fd);return ok;
}
inline bool lease_descriptor(const char* raw) {
    if(!raw||!*raw||*raw<'1'||*raw>'9')return false;
    unsigned long n=0;
    for(;*raw;raw++){
        if(*raw<'0'||*raw>'9')return false;
        unsigned digit=*raw-'0';
        if(n>(static_cast<unsigned long>(INT_MAX)-digit)/10)return false;
        n=n*10+digit;
    }
    struct stat st{};return n>=3&&!fstat(static_cast<int>(n),&st)&&S_ISCHR(st.st_mode);
}
inline bool allowed() {
    struct stat s{};
    if(lstat("/etc/banana/update-enabled",&s)==0||errno!=ENOENT)return false;
    return marker("/etc/banana/board","duolite\n")&&
        marker("/etc/banana/update-family","duolite-rgds-v1\n")&&
        marker("/etc/banana/owner-local-test-only","duolite-owner-local-sd-test-not-ota-v1.0\n")&&
        marker("/etc/banana/duolite-pirry-owner-test","duolite-pirry-owner-test-v1\n")&&
        exact_env("BANANA_SATURN_OWNER_TEST","1")&&
        exact_env("BANANA_SATURN_OWNER_TEST_SESSION","duolite-pirry-owner-test-v1")&&
        exact_env("BANANA_SATURN_LITE_NATIVE","1")&&
        exact_env("SDL_VIDEODRIVER","offscreen")&&exact_env("SDL_BANANA_PANELS","top")&&
        exact_env("SDL_BANANA_TOP","DSI-1")&&lease_descriptor(getenv("BANANA_DRM_LEASE_FD"));
}
inline bool ready_path(const char* path) {
    static const char prefix[]="/run/banana/pirry-owner-";
    if(!path||strncmp(path,prefix,sizeof(prefix)-1)!=0)return false;
    const char* token=path+sizeof(prefix)-1;const char* slash=strchr(token,'/');
    if(!slash||slash-token<6||slash-token>32||strcmp(slash,"/ready"))return false;
    for(const char* c=token;c<slash;c++)
        if(!((*c>='a'&&*c<='z')||(*c>='A'&&*c<='Z')||(*c>='0'&&*c<='9')||*c=='_'))return false;
    return true;
}
inline void fail(const char* error) {
    if(!failed.exchange(true))fprintf(stderr,"Pirry owner test: display/lease failure: %s\n",error&&*error?error:"unknown");
}
inline void publish_ready() {
    const char* path=getenv("BANANA_SATURN_READY");
    if(!ready_path(path)){fail("invalid private ready path");return;}
    int fd=open(path,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW,0600);
    if(fd<0){fail("cannot publish private frame receipt");return;}
    bool ok=write(fd,"ready\n",6)==6;
    if(close(fd)||!ok){unlink(path);fail("incomplete private frame receipt");}
}
inline void swap(SDL_Window* window) {
    if(failed.load())return;
    SDL_ClearError();
    SDL_GL_SwapWindow(window); // strict private SDL sets error for failed readback/flip/ack
    const char* error=SDL_GetError();
    if(error&&*error){fail(error);return;}
    if(active.load()&&!ready.exchange(true))publish_ready();
}
} // namespace banana_pirry_owner

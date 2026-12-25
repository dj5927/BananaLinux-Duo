// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <cerrno>
#include <cstring>
#include <cstdlib>
#include <string>
#include <fcntl.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <sys/sysmacros.h>
#include <unistd.h>
namespace banana::duo_duck_test {
inline bool immutable(const char* path,const char* expected=nullptr,bool exec=false) {
    int fd=::open(path,O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC);
    if(fd<0)return false;
    struct stat st{};struct statvfs fs{};char text[128]{};
    bool good=!fstat(fd,&st)&&S_ISREG(st.st_mode)&&st.st_uid==0&&!(st.st_mode&022)&&
        !fstatvfs(fd,&fs)&&(fs.f_flag&ST_RDONLY);
    if(exec)good=good&&(st.st_mode&0111);
    if(expected) {
        size_t n=std::strlen(expected);
        good=good&&n<sizeof text&&st.st_size==static_cast<off_t>(n)&&
          read(fd,text,sizeof text)==static_cast<ssize_t>(n)&&!memcmp(text,expected,n);
    }
    close(fd);return good;
}
inline bool ready() {
    struct stat st{};
    return lstat("/etc/banana/update-enabled",&st)<0&&errno==ENOENT&&
        immutable("/etc/banana/board","duolite\n")&&
        immutable("/etc/banana/owner-local-test-only","duolite-owner-local-sd-test-not-ota-v1.0\n")&&
        immutable("/etc/banana/duolite-duck-owner-test","duolite-duck-owner-test-v1\n")&&
        immutable("/usr/lib/banana/duckstation/owner-test/duckstation-nogui",nullptr,true)&&
        immutable("/usr/libexec/banana/run-duckstation-lite-test",nullptr,true);
}

// DuckStation remains exit-only in the lower UI. These names describe the
// already-owned child session; exporting the pause name does NOT create a
// pause file, arm a pause action, or enable a top/menu overlay.
struct LowerSessionPaths {
    std::string directory,fifo,pauseName,statusName,pause,status;
};
inline LowerSessionPaths lowerSessionPaths(pid_t pid,const std::string& directory="/run/banana") {
    LowerSessionPaths p;
    p.directory=directory;p.fifo=directory+"/retroarch.cmd";
    p.pauseName="rpg-pause-"+std::to_string(pid);
    p.statusName="mkxp-status-"+std::to_string(pid);
    p.pause=directory+"/"+p.pauseName;p.status=directory+"/"+p.statusName;
    return p;
}
inline void clearLowerEnvironment() {
    unsetenv("BANANA_RA_CMD");unsetenv("BANANA_SA_PAUSE_FILE");unsetenv("BANANA_EASY_STATUS_FILE");
}
inline bool publishLowerEnvironment(const LowerSessionPaths& p) {
    clearLowerEnvironment();
    if(setenv("BANANA_RA_CMD",p.fifo.c_str(),1) ||
       setenv("BANANA_SA_PAUSE_FILE",p.pause.c_str(),1) ||
       setenv("BANANA_EASY_STATUS_FILE",p.status.c_str(),1)) {
        const int e=errno;clearLowerEnvironment();errno=e;return false;
    }
    return true;
}
inline bool staleSessionFile(int dir,const std::string& name,uid_t owner) {
    struct stat st{};
    if(fstatat(dir,name.c_str(),&st,AT_SYMLINK_NOFOLLOW)<0)return errno==ENOENT;
    if(!S_ISREG(st.st_mode)||st.st_uid!=owner||st.st_nlink!=1||(st.st_mode&022)) {
        errno=EINVAL;return false;
    }
    return unlinkat(dir,name.c_str(),0)==0;
}
// Parameterized only for the unprivileged synthetic fork/exec fixture.
// Production below always supplies exactly /run/banana, current child PID
// and root UID. No environment-controlled paths are admitted.
inline bool prepareLowerSessionAt(int commandFd,const LowerSessionPaths& p,uid_t owner) {
    clearLowerEnvironment();
    const auto exact=lowerSessionPaths(getpid(),p.directory);
    if(p.directory.empty()||p.directory[0]!='/'||p.fifo!=exact.fifo||
       p.pauseName!=exact.pauseName||p.statusName!=exact.statusName||
       p.pause!=exact.pause||p.status!=exact.status) {errno=EINVAL;return false;}
    const int dir=::open(p.directory.c_str(),O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
    if(dir<0)return false;
    struct stat ds{},held{},named{};
    const int flags=fcntl(commandFd,F_GETFL),fdFlags=fcntl(commandFd,F_GETFD);
    const bool live=!fstat(dir,&ds)&&S_ISDIR(ds.st_mode)&&ds.st_uid==owner&&!(ds.st_mode&022)&&
        commandFd>=3&&flags>=0&&fdFlags>=0&&(flags&O_ACCMODE)==O_RDWR&&(flags&O_NONBLOCK)&&(fdFlags&FD_CLOEXEC)&&
        !fstat(commandFd,&held)&&S_ISFIFO(held.st_mode)&&held.st_uid==owner&&(held.st_mode&0777)==0600&&
        !fstatat(dir,"retroarch.cmd",&named,AT_SYMLINK_NOFOLLOW)&&S_ISFIFO(named.st_mode)&&
        held.st_dev==named.st_dev&&held.st_ino==named.st_ino;
    if(!live){::close(dir);errno=EINVAL;return false;}
    const bool reset=staleSessionFile(dir,p.pauseName,owner)&&staleSessionFile(dir,p.statusName,owner);
    const int saved=errno;::close(dir);
    if(!reset){errno=saved;return false;}
    return publishLowerEnvironment(p);
}
inline bool liveInheritedLease(int fd) {
    struct stat st{};
    const int flags=fcntl(fd,F_GETFD);
    return fd>=3&&flags>=0&&!(flags&FD_CLOEXEC)&&!fstat(fd,&st)&&S_ISCHR(st.st_mode)&&major(st.st_rdev)==226;
}
inline bool publishChildLowerSession(int leaseFd,int commandFd) {
    clearLowerEnvironment();
    // The parent has already checked the exact 3-object upper kernel lease.
    // The child must still hold that inheritable DRM FD and the same lower
    // FIFO immediately before the direct exec; never substitute another FD.
    if(leaseFd==commandFd||!liveInheritedLease(leaseFd)) {errno=EINVAL;return false;}
    if(!prepareLowerSessionAt(commandFd,lowerSessionPaths(getpid()),0))return false;
    if(setenv("BANANA_DRM_LEASE_FD",std::to_string(leaseFd).c_str(),1)) {
        const int e=errno;clearLowerEnvironment();errno=e;return false;
    }
    return true;
}
}

// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <cerrno>
#include <cstring>
#include <fcntl.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <unistd.h>
namespace banana::duo_superdrastic_test {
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
        immutable("/etc/banana/duolite-superdrastic-owner-test","duolite-superdrastic-owner-test-v1\n")&&
        immutable("/usr/lib/banana/superdrastic/owner-test/drastic",nullptr,true)&&
        immutable("/usr/lib/banana/superdrastic/owner-test/libsuperdrastic-owner-test.so")&&
        immutable("/usr/libexec/banana/run-superdrastic-lite-test",nullptr,true);
}
}

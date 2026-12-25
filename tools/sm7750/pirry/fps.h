// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>

namespace pirry_fps {
// Called by the emulation loop. The supervisor publishes one numbered
// request at a time in its private, per-process working directory.
inline bool poll(int& visible, unsigned& last) {
    const char* request=getenv("BANANA_SATURN_FPS");
    const char* ack=getenv("BANANA_SATURN_CONTROL_ACK");
    if (!request || !ack) return false;
    int fd=open(request,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
    if (fd<0) return false;
    struct stat st{};
    char buf[12]{};
    bool valid=!fstat(fd,&st) && S_ISREG(st.st_mode) && st.st_uid==geteuid() &&
        st.st_nlink==1 && st.st_size>=2 && st.st_size<=11 &&
        read(fd,buf,sizeof buf)==st.st_size;
    close(fd);
    if (!valid || buf[0]<'1' || buf[0]>'9' || buf[st.st_size-1]!='\n') return false;
    unsigned long long seq=0;
    for (int i=0;i<st.st_size-1;i++) {
        if (buf[i]<'0' || buf[i]>'9') return false;
        seq=seq*10+(buf[i]-'0');
    }
    if (seq!=last+1ULL || seq>2147483647) return false;
    char tmp[512];
    int n=snprintf(tmp,sizeof tmp,"%s.tmp",ack);
    if (n<0 || n>=static_cast<int>(sizeof tmp)) return false;
    fd=open(tmp,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW,0600);
    if (fd<0) return false;
    char reply[32];
    n=snprintf(reply,sizeof reply,"%u fps %s\n",unsigned(seq),visible?"off":"on");
    bool complete=write(fd,reply,n)==n;
    if (close(fd) || !complete || unlink(request)) {unlink(tmp);return false;}
    const int before=visible;
    visible=!before;
    if (renameat2(AT_FDCWD,tmp,AT_FDCWD,ack,RENAME_NOREPLACE)) {
        visible=before;
        unlink(tmp);
        return false;
    }
    last=unsigned(seq);
    return true;
}
}

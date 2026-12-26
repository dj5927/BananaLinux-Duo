// SPDX-License-Identifier: GPL-2.0-or-later
#define BANANA_SM7750_OWNER_TEST 1
#include "sm7750-owner-test.h"
#include "display.h"
#include <sys/statvfs.h>
#include <charconv>
#include <cstring>
static bool exact(const char *key,const std::string &value) {
    const char *s=getenv(key);
    return s && s==value;
}
int main() {
    struct stat st{};
    struct statvfs fs{};
    const char *model=getenv("BANANA_BOARD");
    const char *raw=getenv("BANANA_DRM_LEASE_FD");
    if (!model || !raw || getuid()!=1000 || geteuid()!=1000 ||
        statvfs("/",&fs) || !(fs.f_flag&ST_RDONLY) ||
        !banana::sm7750owner::admitted(model) ||
        !exact("BANANA_SYSTEM","easyrpg") ||
        !exact("BANANA_SM7750_SA_TOP_LEASE",model) ||
        !exact("BANANA_DUO_EASYRPG_SESSION","sm7750-easyrpg-owner-v1") ||
        !exact("BANANA_TOP","DSI-1") || !exact("BANANA_BOTTOM","DSI-2") ||
        !exact("BANANA_TOP_ROTATION","270") ||
        !exact("BANANA_RA_CMD","/run/banana/retroarch.cmd") ||
        lstat("/run/banana/retroarch.cmd",&st) || !S_ISFIFO(st.st_mode) ||
        st.st_uid!=1000 || (st.st_mode&0077)) return 69;
    int fd=-1;
    auto end=raw+strlen(raw);
    auto parsed=std::from_chars(raw,end,fd);
    if(parsed.ec!=std::errc{} || parsed.ptr!=end || fd<3 ||
       fstat(fd,&st) || !S_ISCHR(st.st_mode)) return 69;
    return sm_saturn::upper([fd](unsigned long op,void *arg){
        return ioctl(fd,op,arg)==0;
    }) ? 0 : 69;
}

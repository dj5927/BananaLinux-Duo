#pragma once
#include <fstream>
#include <string>
#include <string_view>
#ifdef BANANA_SM7750_OWNER_TEST
#include <fcntl.h>
#include <sys/stat.h>
#include <sys/statfs.h>
#include <linux/magic.h>
#include <unistd.h>
#endif
namespace banana::sm7750owner {
inline bool admitted(std::string_view model) {
#ifdef BANANA_SM7750_OWNER_TEST
    const std::string uuid=model=="retroid-duo"?"42453331-03":model=="retroid-duo-lite-plus"?"42453332-03":"";
    if(uuid.empty())return false;
    const std::string body="sm7750-owner-test-v1 "+std::string(model)+" "+uuid+"\n";
    int fd=open("/run/banana-sm7750-owner-test",O_RDONLY|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK);
    if(fd<0)return false;
    struct stat st{};struct statfs fs{};char b[128];
    bool ok=!fstat(fd,&st)&&S_ISREG(st.st_mode)&&st.st_uid==0&&st.st_gid==0&&(st.st_mode&0777)==0444&&
            !fstatfs(fd,&fs)&&fs.f_type==TMPFS_MAGIC&&st.st_size==(off_t)body.size();
    ssize_t n=ok?read(fd,b,sizeof b):-1;close(fd);
    if(n!=(ssize_t)body.size()||std::string_view(b,(size_t)n)!=body)return false;
    std::string cmd;std::getline(std::ifstream("/proc/cmdline"),cmd);
    return cmd=="ro banana.sm7750.beta3-owner-test=1 banana.sm7750.board="+std::string(model)+" root=PARTUUID="+uuid;
#else
    (void)model;return false;
#endif
}
}

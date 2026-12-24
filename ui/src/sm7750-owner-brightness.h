#pragma once
#include "sm7750-owner-test.h"
#ifdef BANANA_SM7750_OWNER_TEST
#include <sys/socket.h>
#include <sys/un.h>
#include <sys/stat.h>
#include <unistd.h>
#include <cstdlib>
#include <string>
#endif
namespace banana::sm7750owner {
inline int brightness(std::string_view model,bool bottom,int value=-1) {
#ifdef BANANA_SM7750_OWNER_TEST
    if(!admitted(model)||value>100||(value!=-1&&value<5))return -1;
    const char* path="/run/banana-sm7750-brightness.sock";struct stat st{};
    if(lstat(path,&st)||!S_ISSOCK(st.st_mode)||st.st_uid!=0||st.st_gid!=1000||(st.st_mode&0777)!=0660)return -1;
    int fd=socket(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0);if(fd<0)return -1;
    timeval tv{0,250000};setsockopt(fd,SOL_SOCKET,SO_RCVTIMEO,&tv,sizeof tv);setsockopt(fd,SOL_SOCKET,SO_SNDTIMEO,&tv,sizeof tv);
    sockaddr_un a{};a.sun_family=AF_UNIX;std::string role=bottom?"bottom":"top";
    const std::string req=value<0?"get "+role:"set "+role+" "+std::to_string(value);
    std::string_view pv(path);pv.copy(a.sun_path,sizeof a.sun_path-1);
    int result=-1;char b[8]={};
    if(!connect(fd,reinterpret_cast<sockaddr*>(&a),sizeof a)&&send(fd,req.data(),req.size(),MSG_NOSIGNAL)==(ssize_t)req.size()) {
        ssize_t n=recv(fd,b,sizeof b-1,0); if(n>0&&n<=3&&std::string_view(b,(size_t)n).find_first_not_of("0123456789")==std::string_view::npos) {
            int x=atoi(b);if(x>=0&&x<=100)result=x;
        }
    }
    close(fd);return result;
#else
    (void)model;(void)bottom;(void)value;return -1;
#endif
}
}

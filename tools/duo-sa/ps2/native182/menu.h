// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "game-ini.h"
#include <fcntl.h>
#include <unistd.h>
#include <cstdlib>
namespace banana_game_ini {
class Menu {
    Changes initial{};
    std::string serial, prefix;
    u32 crc=0;
    static constexpr const char* names[]={"ps2_resolution","ee_cycle_rate","ee_cycle_skip","turbo_speed","fast_boot"};
    bool read(const char* path,Changes& out) const {
        int fd=open(path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
        if(fd<0)return errno==ENOENT;
        struct stat info{};
        if(fstat(fd,&info)!=0||!S_ISREG(info.st_mode)||info.st_size<0||info.st_size>4*1024*1024){
            close(fd);
            return false;
        }
        std::string data(info.st_size,'\0');
        size_t pos=0;
        while(pos<data.size()){
            ssize_t n=::read(fd,data.data()+pos,data.size()-pos);
            if(n<0&&errno==EINTR)continue;
            if(n<=0){close(fd);return false;}
            pos+=n;
        }
        char extra;
        bool valid=::read(fd,&extra,1)==0;
        close(fd);
        if(!valid||data.find('\0')!=std::string::npos)return false;
        std::string_view rest(data);
        while(!rest.empty()){
            auto line=rest.substr(0,rest.find('\n'));
            rest.remove_prefix(std::min(rest.size(),line.size()+1));
            if(!line.starts_with(prefix))continue;
            line.remove_prefix(prefix.size());
            for(size_t i=0;i<out.size();++i){
                std::string key=std::string(names[i])+" = ";
                if(line.starts_with(key))out[i]=line.substr(key.size());
            }
        }
        return true;
    }
public:
    void begin(const char* path,const char* game,const std::string& id,u32 disc){
        crc=0;
        if(!game||!*game||!disc||id.empty())return;
        prefix.clear();
        for(auto p=(const unsigned char*)game;*p;p++){
            if(prefix.size()>=8192)return;
            const char* digits="0123456789abcdef";
            prefix+=digits[*p>>4];prefix+=digits[*p&15];
        }
        prefix+='.';
        initial={};
        if(!read(path,initial))return;
        serial=id;
        crc=disc;
    }
    bool finish(const char* path,const std::string& id,u32 disc){
        u32 previous=crc;
        crc=0;
        if(!previous)return true;
        if(previous!=disc||serial!=id)return false;
        Changes edits{};
        if(!read(path,edits))return false;
        bool changed=false;
        for(size_t i=0;i<edits.size();++i){
            if(edits[i]==initial[i])edits[i].reset();
            if(edits[i])changed=true;
        }
        return !changed||save(serial,disc,edits);
    }
};
}

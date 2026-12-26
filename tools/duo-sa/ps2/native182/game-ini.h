// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "pcsx2/VMManager.h"
#include "pcsx2/Config.h"
#include "pcsx2/INISettingsInterface.h"
#include <array>
#include <algorithm>
#include <cerrno>
#include <fmt/format.h>
#include <optional>
#include <string_view>
#include <sys/stat.h>
namespace banana_game_ini {
struct Field {
    const char *section, *key;
    std::array<std::string_view,3> allowed;
};
inline constexpr Field fields[]={
    {"EmuCore/GS","upscale_multiplier",{"1","1.5","2"}},
    {"EmuCore/Speedhacks","EECycleRate",{"0","-1","-2"}},
    {"EmuCore/Speedhacks","EECycleSkip",{"0","1",""}},
    {"Framerate","TurboScalar",{"1.5","2",""}},
    {"EmuCore","EnableFastBoot",{"true","false",""}}
};
// A missing edit preserves the user's existing native key. "auto" explicitly
// removes only that override, so the base layer supplies the effective value.
using Changes=std::array<std::optional<std::string>,std::size(fields)>;
inline bool save(std::string_view serial,u32 crc,const Changes& changes) {
    if (!crc || serial.empty() || EmuFolders::GameSettings.empty()) return false;
    for (char c:serial)
        if (!((c>='A'&&c<='Z')||(c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='-'||c=='_')) return false;
    if(serial.size()>64)return false;
    for(size_t i=0;i<changes.size();i++){
        if(!changes[i]||*changes[i]=="auto")continue;
        const auto& options=fields[i].allowed;
        if(changes[i]->empty()||std::find(options.begin(),options.end(),*changes[i])==options.end())return false;
    }
    struct stat st{};
    if(lstat(EmuFolders::GameSettings.c_str(),&st)!=0||!S_ISDIR(st.st_mode))return false;
    const auto path=VMManager::FindGameSettingsPath(serial,crc);
    const auto canonical=EmuFolders::GameSettings+"/"+std::string(serial)+"_"+fmt::format("{:08X}.ini",crc);
    const auto legacy=EmuFolders::GameSettings+"/"+fmt::format("{:08X}.ini",crc);
    if(path!=canonical && path!=legacy)return false;
    if(lstat(path.c_str(),&st)==0){
        if(!S_ISREG(st.st_mode)||st.st_nlink!=1)return false;
    }else if(errno!=ENOENT)return false;
    INISettingsInterface cfg(path);
    if(!cfg.LoadForEdit())return false;
    for(size_t i=0;i<changes.size();i++){
        if(!changes[i])continue;
        const auto& f=fields[i];
        const auto& v=*changes[i];
        std::string previous;
        bool found=cfg.GetStringValue(f.section,f.key,&previous);
        if(v=="auto"){
            if(found)cfg.DeleteValue(f.section,f.key);
        }else if(!found||previous!=v){
            cfg.SetStringValue(f.section,f.key,v.c_str());
        }
    }
    return !cfg.IsDirty()||cfg.Save();
}
}

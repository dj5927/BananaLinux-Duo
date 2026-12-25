// SM7750 staged userspace has exactly these first-party game cores.
// Keep the list in sync with userspace-qualification.py and the launch gate.
#pragma once
#include <array>
#include "sm7750-owner-test.h"
#include <cstdlib>
#include <fstream>
#include <string>
#include <string_view>
#include <unistd.h>
#include <sys/stat.h>

namespace banana::sm7750caps {
inline bool board(std::string_view name)
{
    return name=="retroid-duo" || name=="retroid-duo-lite-plus";
}
struct Route { std::string_view system, core; };
inline constexpr std::array<Route,6> routes{{
    {"gb","gambatte"},{"gbc","gambatte"},{"gba","gpsp"},{"gba","mgba"},
    {"nes","fceumm"},{"snes","snes9x"}
}};
inline bool owner() { return sm7750owner::admitted("retroid-duo") || sm7750owner::admitted("retroid-duo-lite-plus"); }
inline constexpr Route ownerRoutes[]={
 {"dos","dosbox_pure"},{"c64","vice_x64sc"},{"msx","bluemsx"},{"zxspectrum","fuse"},{"n64","mupen64plus_next"},{"fbneo","fbneo"},{"pico-8","fake08"},
 {"nes","banananes"},{"megadrive","genesis_plus_gx"},{"megadrive","picodrive"},
 {"pcengine","mednafen_pce_fast"},{"pcenginecd","mednafen_pce_fast"},{"pc98","kairo98"},
 {"wonderswan","mednafen_wswan"},{"wonderswancolor","mednafen_wswan"},
 {"ngp","mednafen_ngp"},{"ngpc","mednafen_ngp"},{"psx","pcsx_rearmed"},{"psx","swanstation"}
};
inline bool shipped(std::string_view core)
{
    // Never select a sideloaded core or test fixture through the environment.
    const std::string path="/usr/lib/libretro/"+std::string(core)+"_libretro.so";
    struct stat st{}; if(lstat(path.c_str(),&st)!=0 || !S_ISREG(st.st_mode)) return false;
    unsigned char h[20]={};
    std::ifstream f(path,std::ios::binary);
    return bool(f.read(reinterpret_cast<char*>(h),sizeof h)) &&
        h[0]==0x7f && h[1]=='E' && h[2]=='L' && h[3]=='F' && h[4]==2 && h[5]==1 &&
        h[16]==3 && h[17]==0 && h[18]==183 && h[19]==0;
}
inline bool permits(std::string_view system,std::string_view core)
{
    for (const auto& item:routes)
        if (item.system==system && item.core==core) return shipped(core);
    if(owner()) for(const auto& item:ownerRoutes) if(item.system==system&&item.core==core)return shipped(core);
    return false;
}
inline bool system(std::string_view id)
{
    for (const auto& item:routes)
        if (item.system==id && shipped(item.core)) return true;
    if(owner()) for(const auto& item:ownerRoutes) if(item.system==id&&shipped(item.core))return true;
    return false;
}
inline bool gameRun(std::string_view system,std::string_view run)
{
    constexpr std::string_view pre="/usr/libexec/banana/run-retroarch ";
    constexpr std::string_view end=" %ROM%";
    return run.substr(0,pre.size())==pre && run.size()>pre.size()+end.size() &&
        run.substr(run.size()-end.size())==end &&
        permits(system,run.substr(pre.size(),run.size()-pre.size()-end.size()));
}
inline std::string qualifiedStockRun(std::string_view id,std::string_view authored)
{
    // The inherited .41 NES route defaults to BananaNES, which this exact
    // userspace does not ship. Replace only that historical stock command.
    if (id=="nes" && authored=="/usr/libexec/banana/run-retroarch banananes %ROM%" &&
        !owner() && permits("nes","fceumm"))
        return "/usr/libexec/banana/run-retroarch fceumm %ROM%";
    return std::string(authored);
}
inline bool stockSystem(std::string_view id)
{
    for (const auto key:{"nds","gba","gbc","gb","nes","snes","megadrive","dos","c64","pcengine",
            "pcenginecd","pc98","wonderswan","wonderswancolor","msx","ngp","ngpc","zxspectrum",
            "psx","psp","saturn","dreamcast","n64","gameandwatch","fbneo","easyrpg","mkxp",
            "dodakvarter","rocknixdsstore","activity","randomizer","retroarch","easycast033",
            "pico-8","ports","n3ds","3ds_native","scummvm"})
        if (id==key) return true;
    return false;
}
inline bool stockPeelTile(const std::string& path)
{
    char raw[256];
    std::ifstream f(path,std::ios::binary);
    f.read(raw,sizeof raw);
    if(!f.eof()) return false;
    const std::string_view script(raw,static_cast<size_t>(f.gcount()));
    return script=="#!/bin/sh\nexec /usr/libexec/banana/peel-3ds tool \"$@\"\n" ||
           script=="#!/bin/sh\nexec /usr/libexec/banana/peel-3ds tool\n" ||
           script=="#!/bin/sh\nexec /usr/libexec/banana/peel-3ds library\n";
}
inline bool stockRun(std::string_view run)
{
    constexpr std::string_view pre="/usr/libexec/banana/";
    if (run.substr(0,pre.size())!=pre) return false;
    run.remove_prefix(pre.size());
    const auto f=run.substr(0,run.find(' '));
    for (const auto name:{"run-retroarch","run-nds","run-ps1","run-pico8","run-rpg","run-easyemu",
            "run-nintendo-3ds","run-3ds-native","run-kyuhachi","run-easycast-033","run-yabadabadoo",
            "run-saturn","run-lizahar3dsen","run-scummvm","run-3ds","run-mame-gnw","run-ra-menu",
            "run-dodakvarter","run-activity","run-randomizer","peel-3ds","run-ports","run-port","run-store","run-bank","run-gw"})
        if (f==name) return true;
    return false;
}
}

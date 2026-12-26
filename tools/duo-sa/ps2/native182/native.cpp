// SPDX-License-Identifier: GPL-3.0-or-later
#include "menu.h"
#include "pcsx2/LayeredSettingsInterface.h"
#include <cstdio>
#include <fstream>
#include <unistd.h>
#define CHECK(x) do {if(!(x)){fprintf(stderr,"FAIL line %d %s\n",__LINE__,#x);return 1;}}while(false)
extern "C" int __wrap_main(int argc,char**argv){
    using namespace banana_game_ini;
    CHECK(argc==2);
    EmuFolders::GameSettings=argv[1];
    const std::string serial="SLPM-12345";
    const u32 crc=0x1234abc;
    auto path=VMManager::FindGameSettingsPath(serial,crc);
    CHECK(path==std::string(argv[1])+"/SLPM-12345_01234ABC.ini");
    INISettingsInterface base(std::string(argv[1])+"/../PCSX2.ini");
    for(auto& f:fields)base.SetStringValue(f.section,f.key,f.allowed[0].data());
    CHECK(base.Save());
    Changes edits{};
    edits[0]="auto";
    CHECK(save(serial,crc,edits));
    CHECK(access(path.c_str(),F_OK)!=0);
    edits[0]="2";
    CHECK(!save("../invalid",crc,edits));
    CHECK(!save(serial,0,edits));
    CHECK(!save("",crc,edits));
    std::ofstream(path)<<"[Controls]\nPad = Keep\n[EmuCore/GS]\nRenderer = 14\n";
    unsigned tested=0;
    for(auto res:{"auto","1","1.5","2"})
    for(auto rate:{"auto","0","-1","-2"})
    for(auto skip:{"auto","0","1"})
    for(auto turbo:{"auto","1.5","2"})
    for(auto fast:{"auto","true","false"}){
        edits={res,rate,skip,turbo,fast};
        CHECK(save(serial,crc,edits));
        INISettingsInterface current(path);
        CHECK(current.Load());
        LayeredSettingsInterface layers;
        layers.SetLayer(LayeredSettingsInterface::LAYER_GAME,&current);
        layers.SetLayer(LayeredSettingsInterface::LAYER_BASE,&base);
        std::string val;
        CHECK(current.GetStringValue("Controls","Pad",&val)&&val=="Keep");
        CHECK(current.GetStringValue("EmuCore/GS","Renderer",&val)&&val=="14");
        for(size_t i=0;i<edits.size();++i){
            auto& f=fields[i];
            bool inherit=edits[i]=="auto";
            CHECK(current.ContainsValue(f.section,f.key)!=inherit);
            CHECK(layers.GetStringValue(f.section,f.key,&val));
            CHECK(val==(inherit?f.allowed[0]:std::string_view(*edits[i])));
        }
        bool boot=false;
        CHECK(layers.GetBoolValue("EmuCore","EnableFastBoot",&boot));
        CHECK(boot==(edits[4]!="false"));
        ++tested;
    }
    CHECK(tested==432);
    CHECK(access(VMManager::FindGameSettingsPath(serial,crc+1).c_str(),F_OK)!=0);
    for(size_t i=0;i<edits.size();++i){
        auto bad=edits;
        bad[i]="42";
        CHECK(!save(serial,crc,bad));
    }
    auto legacy=VMManager::GetGameSettingsPath({},crc);
    CHECK(!rename(path.c_str(),legacy.c_str()));
    edits={};edits[0]="1.5";
    CHECK(save(serial,crc,edits));
    CHECK(access(path.c_str(),F_OK)!=0);
    INISettingsInterface old(legacy);
    CHECK(old.Load());
    std::string val;
    CHECK(old.GetStringValue("EmuCore/GS","upscale_multiplier",&val)&&val=="1.5");
    CHECK(old.GetStringValue("EmuCore","EnableFastBoot",&val)&&val=="false");
    CHECK(!unlink(legacy.c_str()));
    std::ofstream(path)<<"[Damaged\nNever = overwrite\n";
    CHECK(!save(serial,crc,edits));
    CHECK(!unlink(path.c_str()));
    CHECK(!symlink(base.GetFileName().c_str(),path.c_str()));
    CHECK(!save(serial,crc,edits));
#include "edits.inc"
    puts("PASS 432 native INI edits, reload, inheritance, legacy lookup, invalid inputs");
    return 0;
}

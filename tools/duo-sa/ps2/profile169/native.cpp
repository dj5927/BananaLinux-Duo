#include <cassert>
#include <iostream>
#include <map>
#include "banana_owner_profile.h"

int main() {
    using namespace banana_armsx2_profile;
    std::string res,rate,skip,turbo,boot;
    size_t count=0;
    while (std::cin>>res>>rate>>skip>>turbo>>boot) {
        std::map<std::string,std::string> vars{
            {"BANANA_OWNER_ARMSX2_PROFILE_V1","1"},
            {"BANANA_OWNER_ARMSX2_RESOLUTION",res},
            {"BANANA_OWNER_ARMSX2_EE_RATE",rate},
            {"BANANA_OWNER_ARMSX2_EE_SKIP",skip},
            {"BANANA_OWNER_ARMSX2_TURBO",turbo},
            {"BANANA_OWNER_ARMSX2_FAST_BOOT",boot}
        };
        auto get=[&](const char *key){return vars.at(key).c_str();};
        Profile profile;
        assert(fromEnvironment(get,profile));
        const auto ini=profile.ini();
        for(auto [key,value]:std::map<std::string,std::string>{
            {"upscale_multiplier",res},{"EECycleRate",rate},{"EECycleSkip",skip},
            {"TurboScalar",turbo},{"EnableFastBoot",boot}
        }) {
            if(value=="auto")assert(ini.find(key)==std::string::npos);
            else assert(ini.find("\n"+key+" = "+value+"\n")!=std::string::npos);
        }
        auto fast=profile.fastBoot();
        assert(fast.has_value()==(boot!="auto"));
        if(fast)assert(*fast==(boot=="true"));
        vars["BANANA_OWNER_ARMSX2_FAST_BOOT"]="invalid";
        assert(!fromEnvironment(get,profile));
        count++;
    }
    assert(count==3456);
    std::cout<<"PASS "<<count<<" native engine profiles\n";
}

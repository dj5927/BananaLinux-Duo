// SPDX-License-Identifier: MIT
#pragma once
#include <algorithm>
#include <cstdint>
#include <set>
#include <vector>
namespace sm7750lease {
struct Plane { uint32_t id, type, crtc, fb; bool canUseSelected; };
inline bool exactRoster(std::vector<uint32_t> roster,uint32_t connector,uint32_t crtc,
                        const std::vector<Plane>& planes) {
    if(!connector || !crtc || connector==crtc || (planes.size()!=1 && planes.size()!=2))return false;
    std::set<uint32_t> expected{connector,crtc};unsigned primary=0,overlay=0;
    for(const auto& p:planes) {
        if(!p.id || !expected.insert(p.id).second || !p.canUseSelected)return false;
        // DRM plane type 1=primary, 0=overlay, 2=cursor.
        if(p.type==1) { ++primary;if(p.crtc!=crtc || !p.fb)return false; }
        else if(p.type==0) { ++overlay;if(p.crtc || p.fb)return false; }
        else return false;
    }
    if(primary!=1 || overlay>1 || roster.size()!=expected.size())return false;
    return std::set<uint32_t>(roster.begin(),roster.end())==expected;
}
}

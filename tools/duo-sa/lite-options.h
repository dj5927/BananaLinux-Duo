#pragma once
#include <string>
namespace lite_video {
struct Option {
    const char *key, *en, *ko, *fallback;
    std::string next(const std::string& v) const {
        const std::string k(key);
        if (k=="ps2_resolution") return v=="1"?"1.5":v=="1.5"?"2":v=="2"?"auto":"1";
        if (k=="ee_cycle_rate") return v=="0"?"-1":v=="-1"?"-2":v=="-2"?"auto":"0";
        if (k=="ee_cycle_skip") return v=="0"?"1":v=="1"?"auto":"0";
        if (k=="turbo_speed") return v=="1.5"?"2":v=="2"?"auto":"1.5";
        if (k=="resolution") return v=="1"?"2":v=="2"?"3":"1";
        if (k=="frameskip") return v=="0"?"1":v=="1"?"2":"0";
        return v=="on"?"off":"on";
    }
    std::string label(std::string v, bool korean) const {
        if (v=="auto") v=fallback;
        if (v=="auto") v=korean?"자동":"Auto"; else if (std::string(key)=="resolution" || std::string(key)=="ps2_resolution" || std::string(key)=="turbo_speed") v+="x";
        if (korean && (v=="on" || v=="off")) v=v=="on"?"켜짐":"꺼짐";
        return std::string(korean?ko:en)+"    "+v;
    }
};
inline int count(const std::string& sys) {
    return sys=="ps2" || sys=="psp" || sys=="dreamcast" || sys=="saturn" ? 4 : sys=="duckstation"?1:0;
}
inline Option option(const std::string& sys, int index) {
    if (sys=="ps2") {
        if (index==0) return {"ps2_resolution","Internal resolution","내부 해상도","auto"};
        if (index==1) return {"ee_cycle_rate","EE cycle rate","EE 사이클 속도","auto"};
        if (index==2) return {"ee_cycle_skip","EE cycle skip","EE 사이클 건너뛰기","auto"};
        return {"turbo_speed","Fast forward speed","빨리 감기 속도","auto"};
    }
    if (index==0) return {"resolution","Internal resolution","내부 해상도",sys=="duckstation"?"1":"auto"};
    if (index==1) return {"frameskip","Frame skipping","프레임 건너뛰기","auto"};
    if (index==2) return {"vsync","VSync","수직 동기화","auto"};
    if (sys=="dreamcast") return {"fps","Show FPS","FPS 표시","auto"};
    return {"sound","Game audio","게임 사운드","auto"};
}
}

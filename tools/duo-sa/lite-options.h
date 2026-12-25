#pragma once
#include <string>
namespace lite_video {
struct Option {
    const char *key, *en, *ko, *fallback;
    std::string next(const std::string& v) const {
        const std::string k(key);
        if (k=="resolution") return v=="1"?"2":v=="2"?"3":"1";
        if (k=="frameskip") return v=="0"?"1":v=="1"?"2":"0";
        return v=="on"?"off":"on";
    }
    std::string label(std::string v, bool korean) const {
        if (v=="auto") v=fallback;
        if (v=="auto") v=korean?"자동":"Auto"; else if (std::string(key)=="resolution") v+="x";
        if (korean && (v=="on" || v=="off")) v=v=="on"?"켜짐":"꺼짐";
        return std::string(korean?ko:en)+"    "+v;
    }
};
inline int count(const std::string& sys) {
    return sys=="psp" || sys=="dreamcast" || sys=="saturn" ? 4 : sys=="duckstation"?1:0;
}
inline Option option(const std::string& sys, int index) {
    if (index==0) return {"resolution","Internal resolution","내부 해상도",sys=="duckstation"?"1":"auto"};
    if (index==1) return {"frameskip","Frame skipping","프레임 건너뛰기","auto"};
    if (index==2) return {"vsync","VSync","수직 동기화","auto"};
    if (sys=="dreamcast") return {"fps","Show FPS","FPS 표시","auto"};
    return {"sound","Game audio","게임 사운드","auto"};
}
}

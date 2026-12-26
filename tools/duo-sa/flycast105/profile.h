#pragma once
#include <cstring>
#include <string_view>

namespace banana_dc {
inline bool profile(std::string_view text) {
    if (text.empty() || text.size()>128) return false;
    unsigned used=0;
    for (;;) {
        auto end=text.find(',');
        auto field=text.substr(0,end);
        unsigned key=0;
        if (field=="config:rend.Resolution=480" || field=="config:rend.Resolution=960" ||
            field=="config:rend.Resolution=1440") key=1;
        if (field=="config:ta.skip=0" || field=="config:ta.skip=1" ||
            field=="config:ta.skip=2") key=2;
        if (field=="config:rend.vsync=yes" || field=="config:rend.vsync=no") key=4;
        if (field=="config:rend.ShowFPS=yes" || field=="config:rend.ShowFPS=no") key=8;
        if (!key || (used&key)) return false;
        used|=key;
        if (end==std::string_view::npos) return true;
        text.remove_prefix(end+1);
    }
}

inline const char* game(int argc, char **argv) {
    if (argc==2) return argv[1];
    if (argc==4 && !std::strcmp(argv[1],"-config") && profile(argv[2]))
        return argv[3];
    return nullptr;
}
}

// Only the immutable Lite image registry confers built-in engine support.
// The merged card registry may contain extra user systems; never confuse it
// with the image capability list when showing stock emulator settings.
#pragma once
#include <cstdlib>
#include <fstream>
#include <set>
#include <string>

namespace banana::duolite {
inline std::set<std::string> qualifiedSystems(const std::string& path)
{
    std::ifstream f(path);
    std::set<std::string> ids;
    std::string id, line;
    auto trim=[](const std::string& s) {
        const auto first=s.find_first_not_of(" \t\r"), last=s.find_last_not_of(" \t\r");
        return first==std::string::npos ? std::string() : s.substr(first,last-first+1);
    };
    while (std::getline(f,line)) {
        line=trim(line);
        if (line.empty() || line.front()=='#') continue;
        if (line.front()=='[') {
            id=line.back()==']' ? trim(line.substr(1,line.size()-2)) : "";
            if (id.find_first_not_of("abcdefghijklmnopqrstuvwxyz0123456789_.-")!=std::string::npos) id.clear();
        } else if (!id.empty()) {
            const auto eq=line.find('=');
            if (eq!=std::string::npos && trim(line.substr(0,eq))=="run" && !trim(line.substr(eq+1)).empty())
                ids.insert(id);
        }
    }
    return ids;
}
inline std::set<std::string> qualifiedSystems()
{
    const char* fixture=std::getenv("BANANA_QUALIFIED_SYSTEMS");
    return qualifiedSystems(fixture && *fixture ? fixture : "/etc/banana/systems.conf");
}
}

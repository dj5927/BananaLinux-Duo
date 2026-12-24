// SPDX-License-Identifier: MIT
#pragma once
#include <arpa/inet.h>
#include <net/if.h>
#include <ifaddrs.h>
#include <string>
#include <cstring>

namespace wifi_address {
inline bool useful(in_addr address)
{
    const uint32_t a=ntohl(address.s_addr);
    return a && (a>>24)!=0 && (a>>24)!=127 && (a>>28)<14;
}
inline std::string select(const ifaddrs* list)
{
    // The board's actual wifi service is wpa_supplicant + udhcpc on wlan0.
    // Don't select an unrelated Ethernet, VPN, loopback, v6 or inactive link.
    for (auto* p=list; p; p=p->ifa_next) {
        if (!p->ifa_name || std::strcmp(p->ifa_name,"wlan0") || !p->ifa_addr ||
            p->ifa_addr->sa_family!=AF_INET ||
            (p->ifa_flags&(IFF_UP|IFF_RUNNING))!=(IFF_UP|IFF_RUNNING)) continue;
        const auto a=reinterpret_cast<const sockaddr_in*>(p->ifa_addr)->sin_addr;
        char text[INET_ADDRSTRLEN];
        if (useful(a) && inet_ntop(AF_INET,&a,text,sizeof text)) return text;
    }
    return {};
}
inline std::string local()
{
    ifaddrs* list=nullptr;
    if (getifaddrs(&list)!=0) return {};
    auto out=select(list);
    freeifaddrs(list);
    return out;
}
inline std::string validated(const std::string& s)
{
    in_addr a{};
    char text[INET_ADDRSTRLEN];
    if (inet_pton(AF_INET,s.c_str(),&a)!=1 || !useful(a) || !inet_ntop(AF_INET,&a,text,sizeof text)) return {};
    return s==text ? s : std::string{};
}
struct Cache
{
    std::string value;
    template<class Query> void refresh(bool connected, Query&& query)
    {
        value=connected ? validated(query()) : std::string{};
    }
};
// Only modified/read under the UI render lock (headless is single-threaded).
inline std::string note;
inline bool timeLimitVisible=false;
}

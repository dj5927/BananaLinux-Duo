// SPDX-License-Identifier: MIT
#include "../src/wifi_address_status.h"
#include <cassert>
#include <cstdio>
int main()
{
    sockaddr_in eth{},wlan{},bad{};
    eth.sin_family=wlan.sin_family=bad.sin_family=AF_INET;
    inet_pton(AF_INET,"10.0.0.2",&eth.sin_addr);
    inet_pton(AF_INET,"192.168.155.20",&wlan.sin_addr);
    inet_pton(AF_INET,"127.0.0.1",&bad.sin_addr);
    ifaddrs entries[3]{};
    char names[][8]={"eth0","wlan0","wlan0"};
    sockaddr_in* addr[]={&eth,&bad,&wlan};
    for(int i=0;i<3;i++){
        entries[i].ifa_name=names[i];
        entries[i].ifa_flags=IFF_UP|IFF_RUNNING;
        entries[i].ifa_addr=reinterpret_cast<sockaddr*>(addr[i]);
        entries[i].ifa_next=i<2?&entries[i+1]:nullptr;
    }
    assert(wifi_address::select(entries)=="192.168.155.20");
    entries[2].ifa_flags=IFF_UP;
    assert(wifi_address::select(entries).empty());
    entries[2].ifa_flags=IFF_RUNNING;
    assert(wifi_address::select(entries).empty());
    entries[2].ifa_flags=IFF_UP|IFF_RUNNING;
    wlan.sin_family=AF_INET6;
    assert(wifi_address::select(entries).empty());
    for(auto s: {"0.0.0.0","127.1.2.3","255.255.255.255","224.0.0.1","::1","192.168.1.5\n","1234","01.2.3.4"})
        assert(wifi_address::validated(s).empty());
    wifi_address::Cache c;
    int calls=0;
    auto q=[&]{++calls;return "192.168.155.20";};
    c.refresh(false,q); assert(c.value.empty() && calls==0);
    c.refresh(true,q); assert(c.value=="192.168.155.20" && calls==1);
    c.refresh(true,[]{return "192.168.155.21";}); assert(c.value=="192.168.155.21");
    c.refresh(true,[]{return "";}); assert(c.value.empty()); // carrier, no DHCP
    c.refresh(true,q); assert(!c.value.empty());
    c.refresh(false,q); assert(c.value.empty() && calls==2);
    std::puts("PASS exact interface, flags, valid IPv4, DHCP change/loss/disconnect");
}

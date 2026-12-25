#include "scanout.h"
#include <cassert>
#include <chrono>
#include <cstdio>
#include <vector>
using namespace banana;
static constexpr int sw=1707,sh=960,pw=1080,ph=1920,stride=pw+7;
static constexpr uint32_t guard=0x12345678;
static double now(){return std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now().time_since_epoch()).count();}
int main(){
    std::vector<uint32_t> src(size_t(sw)*sh),a(size_t(stride)*ph+2,guard),b=a;
    uint32_t state=37;auto rand=[&](){state=state*1664525u+1013904223u;return state;};
    for(auto& x:src)x=rand();
    auto fit=[&](std::vector<uint32_t>& d,const ScanoutRect* rect,bool fast){return fitScanout(reinterpret_cast<uint8_t*>(d.data()+1),stride*4,pw,ph,270,src.data(),sw,sh,rect,fast);};
    assert(fit(a,nullptr,false)==fit(b,nullptr,true));assert(a==b);
    for(int i=0;i<48;i++){
        int x0=rand()%sw,y0=rand()%sh,x1=std::min(sw,x0+1+int(rand()%sw)),y1=std::min(sh,y0+1+int(rand()%sh));
        ScanoutRect r{x0,y0,x1,y1};for(int y=y0;y<y1;y++)for(int x=x0;x<x1;x++)src[size_t(y)*sw+x]=rand();
        assert(fit(a,&r,false)==fit(b,&r,true));assert(a==b);
    }
    for(auto& d:{&a,&b}){assert(d->front()==guard&&d->back()==guard);for(int y=0;y<ph;y++)for(int x=pw;x<stride;x++)assert((*d)[1+size_t(y)*stride+x]==guard);}
    for(int i=0;i<5;i++){
        ScanoutRect r{5+i,17+i,1699-i,946-i};double t=now();for(int j=0;j<12;j++)fit(a,i?&r:nullptr,false);double old=now()-t;
        t=now();for(int j=0;j<12;j++)fit(b,i?&r:nullptr,true);double fast=now()-t;assert(a==b);
        fprintf(stderr,"%s scalar %.3fms vector %.3fms %.2fx\n",i?"partial":"full",old/12,fast/12,old/fast);
    }
    puts("PASS 49 exact full/partial transforms, duplicated indices, odd damage/tails and pitch guards");
}

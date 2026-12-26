#include "prefill.h"
#include <cassert>
#include <cstdio>
#include <vector>
using namespace banana;

int main(){
    unsigned cases=0;
    auto run=[&](std::vector<long> seq,int stop,int waitCode,bool expected){
        unsigned sent=0,attempt=0;
        int now=0;
        const int16_t *base=nullptr;
        bool ok=prefillStereo([&](const int16_t *ptr,unsigned n){
            if(!base)base=ptr;
            assert(ptr==base+sent*2 && n==960-sent && int(attempt)!=stop);
            for(unsigned i=0;i<n*2;++i)assert(!ptr[i]);
            auto w=seq.at(attempt++);
            if(w>0 && w<=long(n))sent+=w;
            return w;
        },[&](int ms){
            assert(ms==2);
            now+=ms;
            return waitCode;
        },[&]{return int(attempt)==stop;},[&]{return now;});
        assert(ok==expected && (sent==960)==ok && now<=20);
        ++cases;
    };
    for(int n=1;n<960;++n){
        run({n,960-n},-1,1,true);
        run({n,-EAGAIN,0,-EINTR,960-n},-1,0,true);
        run({n},1,0,false);
        run({n,-EPIPE},-1,0,false);
    }
    run({960},-1,1,true);
    run({},0,1,false);
    run({961},-1,1,false);
    run({-EAGAIN},-1,-ENODEV,false);
    run(std::vector<long>(960,1),-1,1,true);
    run(std::vector<long>(10,0),-1,0,false);
    run(std::vector<long>(1024,-EINTR),-1,0,false);
    std::printf("PASS %u prefill cases\n",cases);
}

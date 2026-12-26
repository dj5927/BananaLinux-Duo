#include "ps2-release.h"
#include "armsx2-owner-menu.h"
#include <cassert>
#include <cstdio>
using Menu=banana::Armsx2OwnerMenu;
int main(){
    int cases=0, early=0;
    for(int key:{304,305,307,-1})for(int r=-1;r<=401;r++)for(int step:{1,4,12,16}){
        banana::Ps2Release gate;
        Menu menu;
        int sent=0, resumed=-1;
        auto send=[&](const std::string& line){
            ++sent;
            assert(line==(sent==1?"BANANA_MENU PAUSE 1\n":"BANANA_MENU RESUME 2\n"));
            return true;
        };
        assert(menu.request(0));
        menu.tick(0,true,send);
        assert(menu.consume("BANANA_MENU PAUSE OK 1",5)==Menu::Event::OpenEditor);
        gate.dismiss(key,10);
        int observed=-1;
        for(int ms=0;ms<=460;ms++){
            gate.release(key+1,ms+10);
            if(ms==r && gate.pending()){
                gate.release(key,ms+10);observed=ms;
                gate.release(key,ms+11);
            }
            if(ms%step)continue;
            if(!gate.waiting(ms+10))menu.close(ms+10);
            menu.tick(ms+10,true,send);
            if(sent==2 && resumed<0)resumed=ms;
        }
        const int deadline=observed<0?350:observed+20;
        if(resumed<deadline)++early;
        assert(resumed>=0 && resumed<deadline+step && sent==2 && !gate.pending());
        assert(menu.consume("BANANA_MENU RESUME OK 2",471)==Menu::Event::Closed);
        gate.dismiss(key,480);gate.reset();assert(!gate.waiting(481));
        ++cases;
    }
    printf("sequences=%d early=%d\n",cases,early);
    return early?3:0;
}

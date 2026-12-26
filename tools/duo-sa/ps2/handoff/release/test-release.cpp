// SPDX-License-Identifier: MIT
#include "armsx2-owner-menu.h"
#include "ps2-release.h"
#include <cassert>
#include <cstdio>
using Menu=banana::Armsx2OwnerMenu;
int main(){
    for(int button:{304,305,307,-1}){
        for(int release:{0,1,17,70,160,330,349,350,400,-1}){
            Menu menu;banana::Ps2Release gate;
            int sent=0;
            auto send=[&](const std::string& line){
                ++sent;
                assert(line==(sent==1?"BANANA_MENU PAUSE 1\n":"BANANA_MENU RESUME 2\n"));
                return true;
            };
            assert(menu.request(0));
            menu.tick(0,true,send);
            assert(menu.consume("BANANA_MENU PAUSE OK 1",10)==Menu::Event::OpenEditor);
            gate.dismiss(button,20);
            gate.release(button+1,20);
            int deadline=release<0 || release>=330?350:release+20;
            for(int ms=0;ms<=400;ms++){
                if(ms==release)gate.release(button,ms+20);
                if(!gate.waiting(ms+20))menu.close(ms+20);
                menu.tick(ms+20,true,send);
                assert(sent==(ms<deadline?1:2));
                assert(menu.editorOpen()==(ms<deadline));
            }
            assert(menu.consume("BANANA_MENU RESUME OK 2",421)==Menu::Event::Closed);
            assert(!gate.pending()&&!menu.busy());
            gate.dismiss(button,430);
            gate.reset();
            assert(!gate.waiting(431));
        }
    }
    puts("PASS 40 PS2 close sequences, wrong key, timeout, reset and one resume");
}

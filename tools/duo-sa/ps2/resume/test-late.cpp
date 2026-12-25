#include "armsx2-owner-menu.h"
#include <cassert>
#include <iostream>
using Menu=banana::Armsx2OwnerMenu;
using Event=Menu::Event;
int main(){
 for(int scenario=0;scenario<5;++scenario){
    Menu m;
    auto send=[](const std::string&){return true;};
    assert(m.request(0));
    m.tick(0,true,send);
    assert(m.consume("BANANA_MENU PAUSE OK 1",1)==Event::OpenEditor);
    assert(m.close(2));
    if(scenario==0){
        assert(m.tick(805,true,send)==Event::RecoveryRequired);
        assert(m.consume("BANANA_MENU RESUME OK 2",810)==Event::None && m.recovery());
        continue;
    }
    m.tick(3,true,send);
    assert(m.tick(6004,true,send)==Event::RecoveryRequired);
    for(auto s:{"BANANA_MENU PAUSE OK 1","BANANA_MENU RESUME OK 1","BANANA_MENU RESUME OK 3","BANANA_MENU RESUME OK 02"})
        assert(m.consume(s,6010)==Event::None && m.recovery());
    if(scenario==1){
        assert(m.consume("BANANA_MENU RESUME OK 2",6020)==Event::Closed);
    } else if(scenario==2){
        assert(m.retryResume(6020));
        m.tick(6021,true,send);
        assert(m.consume("BANANA_MENU RESUME OK 2",6022)==Event::None);
        assert(m.consume("BANANA_MENU RESUME OK 3",6023)==Event::Closed);
    } else if(scenario==3){
        m.tick(6020,false,send);
        assert(m.consume("BANANA_MENU RESUME OK 2",6030)==Event::None);
    } else {
        assert(m.consume("BANANA_MENU RESUME REFUSED 2",6030)==Event::None && m.recovery());
        continue;
    }
    assert(!m.busy() && m.request(6040));
 }
 std::cout<<"PASS five resume paths\n";
}

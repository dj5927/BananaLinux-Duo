#include "../../src/kairo98-owner-menu.h"
#include <cassert>
#include <string>
#include <vector>
#include <iostream>
using Menu=banana::Kairo98OwnerMenu;
using Event=Menu::Event;
int main(){
    Menu m;Event e;std::vector<std::string> cmds;bool fifo=true;
    auto send=[&](const char* c){if(!fifo)return false;cmds.emplace_back(c);return true;};
    assert(m.request(0));assert(!m.request(0));
    fifo=false;assert(m.tick(0,true,false,send)==Event::None && cmds.empty());
    fifo=true;assert(m.tick(50,true,false,send)==Event::None && cmds.back()=="BANANA_MENU PAUSE\n");
    assert(!m.consume("BANANA_GAME_SETTINGS_OPEN kairo98",60,e));
    assert(m.consume("BANANA_MENU PAUSE OK",100,e)&&e==Event::OpenEditor&&m.editorOpen());
    assert(m.consume("BANANA_MENU PAUSE OK",101,e)&&e==Event::None);
    m.close(110);assert(!m.editorOpen()&&m.busy());
    assert(m.tick(110,true,false,send)==Event::None&&cmds.back()=="BANANA_MENU RESUME\n");
    assert(m.consume("BANANA_MENU RESUME OK",130,e)&&e==Event::Closed&&!m.busy());
    assert(m.request(200));m.tick(200,true,false,send);
    assert(m.tick(1200,true,false,send)==Event::PauseFailed);
    assert(m.consume("BANANA_MENU PAUSE OK",1201,e)&&e==Event::None&&!m.editorOpen());
    m.tick(1201,true,false,send);assert(cmds.back()=="BANANA_MENU RESUME\n");
    m.tick(1701,true,false,send);assert(cmds.back()=="BANANA_MENU RESUME\n");
    assert(m.consume("BANANA_MENU RESUME OK",1800,e)&&e==Event::Closed);
    assert(m.request(2000));m.tick(2000,true,false,send);
    assert(m.consume("BANANA_MENU PAUSE FAIL",2001,e)&&e==Event::PauseFailed);
    fifo=false;assert(m.tick(2001,true,false,send)==Event::None);
    assert(m.tick(4001,true,false,send)==Event::ResumeFailed&&m.busy());
    m.tick(4002,false,false,send);assert(!m.busy());
    fifo=true;assert(m.request(5000));m.tick(5000,true,false,send);
    m.consume("BANANA_MENU PAUSE OK",5001,e);assert(e==Event::OpenEditor);
    m.tick(5002,true,true,send);assert(cmds.back()=="BANANA_MENU RESUME\n"&&!m.editorOpen());
    m.tick(5003,false,true,send);assert(!m.busy());
    for(const auto& cmd:cmds)assert(cmd=="BANANA_MENU PAUSE\n"||cmd=="BANANA_MENU RESUME\n");
    std::cout<<"PASS exact Kairo pause/ack/open, late ack cancellation, bounded retry, close/child/shutdown; no states/advanced/SIGSTOP\n";
}

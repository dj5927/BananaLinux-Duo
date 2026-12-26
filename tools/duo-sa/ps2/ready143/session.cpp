#include "ps2-start.h"
#include <cassert>
#include <iostream>
int main(int argc,char** argv){
    using Menu=banana::Armsx2OwnerMenu;
    using Event=Menu::Event;
    Menu menu;
    std::string status=argv[1];
    uid_t owner=std::stoi(argv[2]);
    std::string line;
    auto send=[](const std::string& message){std::cout<<message<<std::flush;return true;};
    if(argc==4){
        assert(menu.request(0));
        menu.tick(0,true,send);
        assert(menu.tick(2501,true,send)==Event::PauseFailed);
        menu.tick(2502,true,send);
        assert(menu.tick(8503,true,send)==Event::RecoveryRequired);
        std::cout<<"RECOVERY"<<std::endl;
        return 0;
    }
    double t=0;
    while(std::getline(std::cin,line)){
        t+=500;
        if(line=="wait"){
            assert(!banana::requestPs2Editor(menu,true,t,status,owner));
            assert(!menu.busy());
        }else if(line=="cancel"){
            assert(!banana::requestPs2Editor(menu,false,t,status,owner));
            assert(!menu.busy());
        }else if(line=="open"){
            assert(banana::requestPs2Editor(menu,true,t,status,owner));
            menu.tick(t,true,send);
            assert(!banana::requestPs2Editor(menu,true,t,status,owner));
            continue;
        }else if(line=="close"){
            assert(menu.close(t));menu.tick(t,true,send);continue;
        }else{
            banana::owner_sa::Status reply;
            assert(banana::owner_sa::readStatus(status,reply,owner));
            auto event=menu.consume(reply.detail,t);
            if(line=="stale")assert(event==Event::None && !menu.editorOpen());
            else if(line=="paused")assert(event==Event::OpenEditor && menu.editorOpen());
            else assert(line=="resumed" && event==Event::Closed && !menu.busy());
        }
        std::cout<<"OK"<<std::endl;
    }
}

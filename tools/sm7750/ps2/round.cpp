// Isolated file transport test. No VM, graphics device or live controller.
#include "banana_owner_controls.h"
#include "armsx2-owner-menu.h"
#include "sa-owner-controls.h"
#include <cassert>
#include <iostream>
int main(int argc,char** argv){
    assert(argc==2 && geteuid()==1000 && getegid()==1000);
    using Menu=banana::Armsx2OwnerMenu;
    using namespace banana_armsx2;
    Session engine(argv[1]);
    assert(engine.good() && engine.publishCaps());
    Menu menu;
    std::string status=std::string(argv[1])+"/status",line;
    std::cout<<"ready"<<std::endl;
    for(int i=1;i<=32;++i){
        bool pause=i%2;
        assert(pause?menu.request(0):menu.close(0));
        menu.tick(0,true,[](const std::string& cmd){std::cout<<cmd<<std::flush;return true;});
        assert(!menu.editorOpen());
        assert(std::getline(std::cin,line) && line=="take");
        Request req;
        assert(engine.take(req) && req.id==unsigned(i) && req.op==(pause?Op::Pause:Op::Resume));
        assert(engine.reply(req,pause?"pause_ok":"resume_ok"));
        std::cout<<"reply"<<std::endl;
        assert(std::getline(std::cin,line) && line=="read");
        banana::owner_sa::Status out;
        assert(!banana::owner_sa::readStatus(status,out));
        assert(banana::owner_sa::readStatus(status,out,1000) && out.phase=="running");
        assert(menu.consume(out.detail,10)==(pause?Menu::Event::OpenEditor:Menu::Event::Closed));
        assert(menu.editorOpen()==pause);
    }
}

#include <iostream>
#include <cassert>
#include "lite-options.h"
int main() {
    assert(lite_video::count("ps2")==4);
    for(int i=0;i<4;i++) {
        auto opt=lite_video::option("ps2",i);
        std::string value="auto";
        std::cout<<opt.key<<"\t"<<opt.ko;
        for(int j=0;j<6;j++) {
            std::cout<<"\t"<<value;
            value=opt.next(value);
            if(value=="auto")break;
        }
        assert(value=="auto");
        std::cout<<"\n";
    }
}

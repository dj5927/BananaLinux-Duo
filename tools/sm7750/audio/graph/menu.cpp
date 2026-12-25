#include "src/sound.h"
#include "rnds/RndsUI.h"
#include <chrono>
#include <thread>
namespace rnds { ThemeFiles themeFiles; }
int main(int argc,char**argv){
    if(argc!=2)return 1;
    using namespace std::chrono_literals;
    banana::Sound sound(argv[1],true,true);
    sound.prime();
    std::this_thread::sleep_for(1200ms);
    sound.play("scroll");
    std::this_thread::sleep_for(280ms);
    sound.release(false);
    if(!sound.waitReleased(2500))return 2;
    sound.prime();
    std::this_thread::sleep_for(900ms);
    sound.play("select");
    std::this_thread::sleep_for(520ms);
    sound.release(false);
    return sound.waitReleased(2500)?0:3;
}

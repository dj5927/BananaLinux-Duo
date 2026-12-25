#include "src/sound.h"
#include "rnds/RndsUI.h"
#include <chrono>
#include <thread>
#include <cstdio>
namespace rnds { ThemeFiles themeFiles; }
using namespace std::chrono_literals;
static void route(bool nullDevice){
    auto f=fopen("../probe-route.new","wb");
    fputs(nullDevice?"pcm.!default { type asym playback.pcm \"null\" capture.pcm \"null\" }\n":"pcm.!default { type file slave.pcm { type null } file \"../samples.raw\" format \"raw\" }\n",f);
    fclose(f);rename("../probe-route.new","../probe-route");
}
int main(){
    route(true);
    banana::Sound sound("assets/rnds/sounds",true,true);
    sound.prime();
    std::this_thread::sleep_for(1750ms);
    route(false);
    std::this_thread::sleep_for(250ms);
    sound.releaseForGuest(false,false);
    if(!sound.waitReleased(2000))return 3;
    route(true);
    sound.releaseForGuest(false,false);
    bool premature=sound.waitReleased(130);
    route(false);
    bool ready=sound.waitReleased(1200);
    fprintf(stderr,"premature=%d ready=%d\n",premature,ready);
    return premature || !ready;
}

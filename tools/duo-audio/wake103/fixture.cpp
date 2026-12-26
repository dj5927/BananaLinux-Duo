#include "src/sound.h"
#include "rnds/RndsUI.h"
#include <alsa/asoundlib.h>
#include <atomic>
#include <cstdio>
#include <thread>
namespace rnds { ThemeFiles themeFiles; }
using namespace std::chrono_literals;
static int mode;
static std::atomic<unsigned> digest{2166136261u};
static std::atomic<int> attempts{}, accepted{}, silent{};
extern "C" snd_pcm_sframes_t __wrap_snd_pcm_writei(snd_pcm_t*,const void *buf,snd_pcm_uframes_t n) {
    auto samples = static_cast<const int16_t*>(buf);
    bool cue=false;
    for(size_t i=0;i<n*2;++i)cue |= samples[i]!=0;
    if(!cue) { ++silent; std::this_thread::sleep_for(2ms); return n; }
    int index=++attempts;
    if(mode==1 && index<=2)return -ESTRPIPE;
    if(mode==2)return -ESTRPIPE;
    if(mode==3) {
        if(index==1){++accepted;return 1;}
        return -ESTRPIPE;
    }
    if(mode==4 && index==1){std::this_thread::sleep_for(270ms);return -ENODEV;}
    if(mode==5 && index==1)return -ENODEV;
    if(mode==6 && index==1){std::this_thread::sleep_for(75ms);return -ENODEV;}
    unsigned hash=digest.load();
    for(size_t i=0;i<n*2;++i)hash=(hash^static_cast<unsigned short>(samples[i]))*16777619u;
    digest=hash;
    accepted+=n;
    return n;
}
int main(int argc,char** argv) {
    if(argc!=3)return 1;
    mode=std::atoi(argv[2]);
    banana::Sound s(argv[1],true,true);
    s.prime();
    for(int i=0;!silent && i<300;i++)std::this_thread::sleep_for(5ms);
    if(!silent)return 2;
    s.play("scroll");
    if(mode==6){
        for(int i=0;!attempts && i<300;i++)std::this_thread::sleep_for(5ms);
    } else std::this_thread::sleep_for(500ms);
    s.release(false);
    if(!s.waitReleased(1000))return 3;
    std::printf("digest=%08x\n",digest.load());
    std::printf("case=%d attempts=%d frames=%d\n",mode,attempts.load(),accepted.load());
    return 0;
}

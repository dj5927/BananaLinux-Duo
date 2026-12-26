#include "src/sound.h"
#include "rnds/RndsUI.h"
#include <alsa/asoundlib.h>
#include <atomic>
#include <cstdio>
#include <thread>
namespace rnds { ThemeFiles themeFiles; }
using namespace std::chrono_literals;
static int mode;
static std::atomic<unsigned> hash{2166136261u};
static std::atomic<int> first{-1},lead{},calls{},frames{},waits{};
extern "C" int __wrap_snd_pcm_wait(snd_pcm_t*,int ms){
    ++waits;
    std::this_thread::sleep_for(std::chrono::milliseconds(ms));
    return 0;
}
extern "C" snd_pcm_sframes_t __wrap_snd_pcm_writei(snd_pcm_t*,const void* buf,snd_pcm_uframes_t n){
    auto p=static_cast<const int16_t*>(buf);
    bool cue=false;
    for(size_t i=0;i<2*n;i++)cue|=p[i]!=0;
    if(!cue){
        if(first>=0){std::this_thread::sleep_for(2ms);return n;}
        int i=++calls;
        if(i==1){
            if(mode==1)n=1;
            if(mode==2)return -EAGAIN;
            if(mode==3)return -EINTR;
            if(mode==4)return 0;
            if(mode==5)n=959;
        }
        if(mode==6)return -EAGAIN;
        if(mode==7 && i<=4)n=100;
        lead+=n;
        return n;
    }
    if(first<0)first=lead.load();
    unsigned h=hash;
    for(size_t i=0;i<n*2;i++)h=(h^static_cast<unsigned short>(p[i]))*16777619u;
    hash=h;frames+=n;return n;
}
int main(int argc,char**argv){
    if(argc!=3)return 1;
    mode=atoi(argv[2]);
    banana::Sound s(argv[1],true,true);
    s.play("scroll");
    for(int i=0;i<300 && frames<1679;++i)std::this_thread::sleep_for(2ms);
    s.release(false);
    if(!s.waitReleased(1000))return 2;
    printf("%d %d %d %08x %d %d\n",mode,first.load(),frames.load(),hash.load(),calls.load(),waits.load());
}

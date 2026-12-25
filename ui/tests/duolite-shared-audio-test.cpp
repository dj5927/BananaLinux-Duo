#include "../src/sound.h"
#include "../rnds/RndsUI.h"
#include "../src/duolite_shared_audio.h"
#include <alsa/asoundlib.h>
#include <cassert>
#include <atomic>
#include <chrono>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <thread>
#include <cctype>
#include <cstdio>
#include <cstring>
#include "../../system/bananad/duolite-hardware.h"
using namespace std::chrono_literals;
namespace rnds { ThemeFiles themeFiles; }
namespace fs=std::filesystem;
static std::string root;
static std::atomic<int> refs,hwOpen,hwClose,anchors,clients,anchorCloses,clientCloses,writes;
static std::atomic<bool> badType;
static std::atomic<bool> advancePointers{true};
static std::atomic<unsigned long long> mockPointer{0};
static std::string path(const char* p){return root+p;}
static void file(const std::string& p,const std::string& text){std::ofstream f(p);f<<text;f.close();fs::permissions(p,fs::perms::owner_read|fs::perms::owner_write|fs::perms::group_read|fs::perms::others_read);}
static const char* owner="/run/banana/duolite-shared-audio-owner";
static const char* refusal="/run/banana/duolite-shared-audio-refused";
static const char* pending="/run/banana/duolite-shared-audio-quiesce";
static const char* exclusive="/run/banana/duolite-shared-audio-exclusive";
int snd_pcm_open(snd_pcm_t** p,const char* name,int,int){
    bool a=!strcmp(name,"banana_lite_shared");assert(a||!strcmp(name,"default"));
    if(a){assert(fs::exists(path(owner)));++anchors;}else ++clients;
    if(refs.fetch_add(1)==0)++hwOpen;
    *p=new snd_pcm_t{2,a};return 0;
}
static void procPointers(const std::string& path,unsigned long long n){
    const std::string text="state: RUNNING\nhw_ptr      : "+std::to_string(n)+"\nappl_ptr    : "+std::to_string(n+960)+"\n";
    file(path+".new",text);fs::rename(path+".new",path);
}
int snd_pcm_set_params(snd_pcm_t*p,int,int,unsigned ch,unsigned rate,int,unsigned ms){
    assert(ch==2&&rate==48000);
    if(p->anchor){
        assert(ms==60000);
        if(advancePointers){
            auto status=path("/proc/asound/card3/pcm0p/sub0/status");
            auto start=mockPointer.fetch_add(2880);
            procPointers(status,start);
            std::thread([status,start]{std::this_thread::sleep_for(25ms);if(advancePointers)procPointers(status,start+960);}).detach();
        }
    }
    return 0;
}
int snd_pcm_type(snd_pcm_t*p){return p->anchor&&!badType?SND_PCM_TYPE_DMIX:0;}
int snd_pcm_get_params(snd_pcm_t*p,snd_pcm_uframes_t*b,snd_pcm_uframes_t*q){assert(p->anchor);*b=2880;*q=960;return 0;}
int snd_config_update_free_global(){return 0;}
int snd_pcm_state(snd_pcm_t*){return SND_PCM_STATE_PREPARED;}
int snd_pcm_prepare(snd_pcm_t*){return 0;}
int snd_pcm_drop(snd_pcm_t*p){assert(!p->anchor);return 0;}
int snd_pcm_hw_free(snd_pcm_t*p){assert(!p->anchor);return 0;}
int snd_pcm_close(snd_pcm_t*p){
    if(p->anchor){assert(fs::exists(path(owner)));++anchorCloses;}
    else ++clientCloses;
    if(refs.fetch_sub(1)==1)++hwClose;
    delete p;return 0;
}
int snd_pcm_wait(snd_pcm_t*,int){return 0;}
int snd_pcm_recover(snd_pcm_t*,int,int){return 0;}
snd_pcm_sframes_t snd_pcm_writei(snd_pcm_t*p,const void*,snd_pcm_uframes_t n){
    assert(!p->anchor);++writes;std::this_thread::sleep_for(4ms);return n;
}
template<class F>void await(F f){auto until=std::chrono::steady_clock::now()+5s;while(!f()&&std::chrono::steady_clock::now()<until)std::this_thread::sleep_for(5ms);assert(f());}
static std::string config(bool shared){
    struct duo_route r{};r.card=3;r.output=DUO_SPEAKER;r.eq=1;r.shared=shared;
    char c[768],m[192];assert(!duo_format_route(&r,c,sizeof c,m,sizeof m));
    assert(!strcmp(m,"3 PCM\n"));return c;
}
static void route(bool shared){
    std::string q=BANANA_MENU_AUDIO_TEST_ROUTE;file(q+".new",config(shared));fs::rename(q+".new",q);
}
static void wav(const fs::path& p){
    const unsigned rate=48000,ch=2,frames=480,bytes=frames*ch*2;
    std::ofstream f(p,std::ios::binary);
    auto w=[&](uint32_t n,int c){while(c--){f.put((char)n);n>>=8;}};
    f.write("RIFF",4);w(36+bytes,4);f.write("WAVEfmt ",8);w(16,4);
    w(1,2);w(ch,2);w(rate,4);w(rate*ch*2,4);w(ch*2,2);w(16,2);
    f.write("data",4);w(bytes,4);for(unsigned i=0;i<frames*ch;i++)w(1234,2);
}
int main(int argc,char**argv){
    assert(argc==2);
    assert(duo_fan_floor("low")==32);
    assert(!duo_shared_transport_supported()); // daemon production gate, UI mock uses its own fixture
    struct duo_route a{},b{};assert(duo_select_route(&a,&b));b.shared=1;assert(!duo_select_route(&a,&b));
    FILE* cards=tmpfile();assert(cards);fputs(" 3 [RetroidPocketDu ]: fixture\n",cards);rewind(cards);assert(duo_find_card(cards)==3);fclose(cards);
    root=argv[1];fs::create_directories(path("/etc/banana"));fs::create_directories(path("/run/banana"));
    fs::create_directories(path("/proc/asound/card3/pcm0p/sub0"));
    auto status=path("/proc/asound/card3/pcm0p/sub0/status"),hw=path("/proc/asound/card3/pcm0p/sub0/hw_params");
    file(path("/etc/banana/board"),"duolite\n");
    file(path("/etc/banana/owner-local-test-only"),"duolite-owner-local-sd-test-not-ota-v1.0\n");
    file(path("/etc/banana/duolite-owner-shared-audio-test"),"duolite-shared-audio-owner-test-v1\n");
    file(status,"state: RUNNING\nowner_pid: 123\n");
    file(hw,"access: MMAP_INTERLEAVED\nformat: S16_LE\nsubformat: STD\nchannels: 2\nrate: 48000 (48000/1)\nperiod_size: 960\nbuffer_size: 2880\n");
    assert(banana::DuoSharedAnchor::route(config(true))&&!banana::DuoSharedAnchor::route(config(false)));
    auto wrong=config(true);auto at=wrong.find("period_size 960");wrong.replace(at,15,"period_size 480");assert(!banana::DuoSharedAnchor::route(wrong));
    wrong=config(true);at=wrong.find("slave.pcm \"banana_lite_shared\"");assert(at!=std::string::npos);
    wrong.replace(at,strlen("slave.pcm \"banana_lite_shared\""),"slave.pcm \"hw:3,0\"");assert(!banana::DuoSharedAnchor::route(wrong));
    wav(fs::path(root)/"scroll.wav");wav(fs::path(root)/"select.wav");
    route(true);
    {
        banana::Sound sound(root,true,true);
        sound.prime();await([]{return anchors==1&&clients==1&&refs==2&&writes>0;});
        assert(hwOpen==1&&hwClose==0&&fs::exists(path(owner)));
        sound.releaseForGuest(false,true);assert(sound.waitReleased(3500));
        assert(refs==1&&anchorCloses==0&&clientCloses==1&&hwClose==0);
        snd_pcm_t* guest=nullptr;assert(!snd_pcm_open(&guest,"default",0,0));
        assert(refs==2&&hwOpen==1);snd_pcm_close(guest);assert(refs==1&&hwClose==0);
        sound.prime();await([]{return refs==2&&clients==3;});
        assert(anchors==1&&hwOpen==1&&hwClose==0);
        std::cout<<"PASS actual Sound launch/return retains one dmix slave; menu and guest clients close independently\n";
        sound.releaseForGuest(false,false);
        await([]{return refs==0&&fs::exists(path(exclusive));});
        assert(anchorCloses==1&&hwClose==1&&!fs::exists(path(owner)));
        assert(!sound.waitReleased(100));route(false);
        assert(sound.waitReleased(3500));
        sound.prime();await([]{return refs==1;});assert(!fs::exists(path(exclusive)));
        assert(anchors==1&&hwOpen==2);
        std::cout<<"PASS exact direct-only guest waits for direct route and no retained owner; menu return clears exclusivity\n";
        sound.release();assert(refs==0);
        route(true);sound.prime();await([]{return refs==2&&anchors==2;});
        file(path(pending),"");
        await([]{return refs==0&&!fs::exists(path(owner));});
        std::this_thread::sleep_for(150ms);assert(refs==0);
        route(false);fs::remove(path(pending));sound.prime();await([]{return refs==1;});sound.release();
        std::cout<<"PASS UCM/suspend pending closes menu and retained client before ack, refuses reopen until published route\n";
        route(true);advancePointers=false;file(status,"state: PREPARED\n");sound.prime();
        await([]{return fs::exists(path(refusal))&&refs==0&&!fs::exists(path(owner));});
        route(false);sound.prime();await([]{return refs==1;});sound.release();
        std::cout<<"PASS actual underlying non-RUNNING rejects shared candidate, no stale owner, ordinary direct resumes\n";
        fs::remove(path(refusal));
        // RUNNING but no progress was the real Lite silent-route regression.
        file(status,"state: RUNNING\nhw_ptr      : 0\nappl_ptr    : 0\n");route(true);sound.prime();
        await([]{return fs::exists(path(refusal))&&refs==0&&!fs::exists(path(owner));});
        route(false);sound.prime();await([]{return refs==1;});sound.release();
        std::cout<<"PASS RUNNING without real hw/appl pointer advance rejects shared candidate and restores direct\n";
        fs::remove(path(refusal));advancePointers=true;file(status,"state: RUNNING\n");route(true);sound.prime();await([]{return refs==2;});
        sound.releaseForGuest(false,true);assert(sound.waitReleased(3500));
        guest=nullptr;assert(!snd_pcm_open(&guest,"default",0,0));assert(refs==2);
        int anchorBefore=anchors;file(path(pending),"");await([]{return refs==1&&!fs::exists(path(owner));});
        fs::remove(path(pending));std::this_thread::sleep_for(300ms);assert(refs==1&&anchors==anchorBefore);
        snd_pcm_close(guest);sound.prime();await([]{return refs==2;});sound.release();
        std::cout<<"PASS active guest can still own prior PCM; quiesce removes only anchor, never reattaches until reap\n";
    }
    assert(refs==0&&!fs::exists(path(owner)));
}

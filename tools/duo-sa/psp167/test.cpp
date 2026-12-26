#include <cassert>
#include <atomic>
#include <string>
#include "sa-owner-controls.h"
enum class UIMessage {};
enum { VIRTKEY_SAVE_STATE=1,VIRTKEY_LOAD_STATE,VIRTKEY_FASTFORWARD,UISTATE_INGAME };
static std::atomic<bool> bananaFast167{false};
struct {int iCurrentStateSlot=4;} g_Config;
struct State {
    bool fastForward=false,bootPending_=false,active=true,init=true,changing=false,inGame=true;
    int calls=0,slot=-1,action=0;
    State* screenManager(){return this;}
    State* topScreen(){return active?this:nullptr;}
    bool PSP_IsInited(){return init;}
    bool PSP_HasBootRequest(){return changing;}
    int GetUIState(){return inGame?UISTATE_INGAME:0;}
    State& PSP_CoreParameter(){return *this;}
    void ProcessVKey(int key,bool down){
        calls++;slot=g_Config.iCurrentStateSlot;action=key;
        if(key==VIRTKEY_FASTFORWARD)fastForward=down;
    }
    void send(const char* value){
        UIMessage message=static_cast<UIMessage>(0x16701);
#include "dispatch.inc"
    }
};
int main(){
    using namespace banana::owner_sa;
    std::string line="BANANA_SA_CAPS_V1:quit,save,load,menu,fast";
    assert(admitted("psp","running",line)==(Exit|Save|Load|Menu|Fast));
    assert(admitted("psp","starting",line)==Exit);
    assert(admitted("psp","running",line+",fps")==Exit);
    assert(admitted("dreamcast","running",line)==Exit);
    for(int mode=0;mode<6;mode++){
        State s;
        s.active=mode!=1;s.init=mode!=2;s.changing=mode==3;s.inGame=mode!=4;s.bootPending_=mode==5;
        for(auto bad:{"","L0","S6","T0","L","S01","S1a","X4"})s.send(bad);
        assert(!s.calls);
        for(char op:{'S','L'})for(char i='1';i<='5';i++){
            char cmd[]={op,i,0};
            s.send(cmd);
            assert(g_Config.iCurrentStateSlot==4);
            if(!mode)assert(s.slot==i-'1'&&s.action==(op=='S'?VIRTKEY_SAVE_STATE:VIRTKEY_LOAD_STATE));
        }
        s.send("T");assert(bananaFast167.load()==(mode==0));
        s.send("T");assert(!bananaFast167.load());
        assert(s.calls==(mode?0:12));
    }
    puts("PASS PSP slots, fast toggle, activation and exclusions");
}

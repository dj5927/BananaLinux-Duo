#include <SDL3/SDL.h>
#include <fstream>
#include <string>
int main() {
    if(!SDL_Init(SDL_INIT_GAMEPAD)) {fprintf(stderr,"%s\n",SDL_GetError());return 1;}
    std::ifstream maps("/proc/self/maps");
    std::string line;
    bool loaded=false;
    while(std::getline(maps,line)){
        if(line.find("libSDL3.so")!=std::string::npos){
            check(line.find(std::string(std::getenv("LD_LIBRARY_PATH"))+"/libSDL3.so.0")!=std::string::npos);
            loaded=true;
        }
    }
    check(loaded);
    SDL_VirtualJoystickDesc desc{};
    SDL_INIT_INTERFACE(&desc);
    desc.type=SDL_JOYSTICK_TYPE_GAMEPAD;
    desc.nbuttons=16;
    desc.naxes=6;
    desc.name="Banana virtual test pad";
    const auto id=SDL_AttachVirtualJoystick(&desc);
    if(!id && !SDL_strstr(SDL_GetError(),"not built with virtual-joystick")) {
        fprintf(stderr,"attach: %s\n",SDL_GetError());return 2;
    }
    auto pad=id?SDL_OpenGamepad(id):nullptr;
    if(id && !pad){fprintf(stderr,"open: %s\n",SDL_GetError());return 3;}
    auto joy=pad?SDL_GetGamepadJoystick(pad):nullptr;
    for(int i=0;i<16;i++){
        InputBindingKey key{};
        key.source_type=InputSourceType::SDL;
        key.source_subtype=InputSubclass::ControllerButton;
        key.data=i;
        auto press=[&](bool down){
            if(joy)check(SDL_SetJoystickVirtualButton(joy,i,down));
            else {
                SDL_Event synthetic{};
                synthetic.type=down?SDL_EVENT_GAMEPAD_BUTTON_DOWN:SDL_EVENT_GAMEPAD_BUTTON_UP;
                synthetic.gbutton.button=i;
                synthetic.gbutton.down=down;
                check(SDL_PushEvent(&synthetic));
            }
            SDL_PumpEvents();
            SDL_Event e;
            int edges=0;
            while(SDL_PollEvent(&e)){
                if(e.type!=SDL_EVENT_GAMEPAD_BUTTON_DOWN && e.type!=SDL_EVENT_GAMEPAD_BUTTON_UP)continue;
                check(e.gbutton.which==id && e.gbutton.button==i && e.gbutton.down==down);
                InputManager::InvokeEvents(key,e.gbutton.down?1.f:0.f);
                ++edges;
            }
            if(edges!=1){fprintf(stderr,"button %d edges %d\n",i,edges);exit(4);}
        };
        for(int j=0;j<10;j++){
            press(true);
            check(delivered[key.bits]==1);
            gate.enter();
            check(delivered[key.bits]==0);
            const int before=calls;
            press(false);
            press(true);
            gate.leave();
            press(false);
            check(calls==before && delivered[key.bits]==0);
            press(true);press(false);
            check(calls==before+2 && delivered[key.bits]==0);
        }
    }
    for(int i=0;i<4;i++){
        InputBindingKey key{};
        key.source_type=InputSourceType::SDL;
        key.source_subtype=InputSubclass::ControllerAxis;
        key.data=i;
        auto move=[&](int v){
            SDL_Event e{};
            e.type=SDL_EVENT_GAMEPAD_AXIS_MOTION;
            e.gaxis.axis=i;
            e.gaxis.value=v;
            check(SDL_PushEvent(&e));
            int n=0;
            while(SDL_PollEvent(&e)){
                if(e.type!=SDL_EVENT_GAMEPAD_AXIS_MOTION)continue;
                check(e.gaxis.axis==i && e.gaxis.value==v);
                InputManager::InvokeEvents(key,v/32768.f);
                ++n;
            }
            check(n==1);
        };
        for(int sign:{-1,1})for(int center:{-4096,-1,0,1,4096}){
            move(sign*28000);
            gate.enter();
            check(delivered[key.bits]==0);
            int before=calls;
            move(-sign*30000);
            gate.leave();
            move(sign*4097);
            move(center);
            check(calls==before);
            move(sign*28000);
            move(0);
            check(calls==before+2 && delivered[key.bits]==0);
        }
    }
    puts("PASS synthetic axes 40 cycles");
    if(pad)SDL_CloseGamepad(pad);
    if(id)check(SDL_DetachVirtualJoystick(id));
    SDL_Quit();
    puts(id?"PASS virtual SDL gamepad 160 cycles":"PASS synthetic SDL event queue 160 cycles");
}

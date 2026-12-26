#include "pcsx2/Input/InputManager.h"
#include "menu-pad.h"
#include <cstdio>
#include <cstdlib>

static OwnerMenuPad gate;
static std::map<u64,float> delivered;
static int calls;
static void check(bool ok) { if (!ok) std::abort(); }

bool InputManager::InvokeEvents(InputBindingKey key,float value, GenericInputBinding,
                                GenericInputBinding,GenericInputBinding) {
    if (gate.filter(key,value) == InputInterceptHook::CallbackResult::ContinueProcessingEvent) {
        ++calls;
        delivered[key.bits] = value;
    }
    return true;
}

int main() {
    InputBindingKey a{}, stick{}, hat{}, keyboard{};
    a.source_type = InputSourceType::SDL;
    a.source_subtype = InputSubclass::ControllerButton;
    stick=a;
    stick.source_subtype=InputSubclass::ControllerAxis;
    hat=a;
    hat.source_subtype=InputSubclass::ControllerHat;
    keyboard.source_type=InputSourceType::Keyboard;
    auto send=[](InputBindingKey k,float v){InputManager::InvokeEvents(k,v);};
    for (unsigned i=0;i<16;++i) {
        a.source_index=stick.source_index=hat.source_index=i;
        send(a,1);send(stick,-0.9f);send(hat,1);
        gate.enter();
        check(delivered[a.bits]==0 && delivered[stick.bits]==0 && delivered[hat.bits]==0);
        int n=calls;
        gate.enter();
        send(a,0);send(a,1);send(stick,0);send(stick,1);send(hat,0);send(hat,1);
        gate.leave();
        send(stick,0.7f);send(a,1);send(hat,1);
        check(calls==n);
        send(a,0);send(stick,0.04f);send(hat,0);
        check(calls==n);
        send(a,1);send(stick,0.9f);send(hat,1);
        check(calls==n+3);
        send(a,0);send(stick,0.03f);send(hat,0);
        gate.enter();
        check(delivered[stick.bits]==0);
        send(keyboard,1);check(delivered[keyboard.bits]==1);
        send(keyboard,0);
        gate.leave();
        send(stick,-1);check(delivered[stick.bits]==-1);
        send(stick,0);
    }
    std::puts("PASS 16 SDL pad IDs, pause, held button/hat, axis drift, resume, keyboard");
}

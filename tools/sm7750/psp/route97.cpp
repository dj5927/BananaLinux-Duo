#include "lower-pad.h"
#include "channel97.h"
#include <cassert>
#include <cstdio>
#include <vector>

int main() {
    const auto marker = "/run/banana/rpg-pause-" + std::to_string(getppid());
    int pair[2];
    for (auto kind : {SOCK_STREAM, SOCK_DGRAM}) {
        assert(socketpair(AF_UNIX, kind, 0, pair)==0);
        const auto fd = std::to_string(pair[1]);
        assert(lowerChannel(marker.c_str(),fd.c_str()) == (kind == SOCK_DGRAM));
        assert(!lowerChannel(nullptr,fd.c_str()));
        assert(!lowerChannel((marker+"1").c_str(),fd.c_str()));
        assert(!lowerChannel(marker.c_str(),(fd+"x").c_str()));
        assert(!lowerChannel(marker.c_str(),("0"+fd).c_str()));
        close(pair[0]);
        close(pair[1]);
        assert(!lowerChannel(marker.c_str(),fd.c_str()));
    }
    std::puts("PASS parent marker and connected UNIX datagram control");
    LowerPad gate;
    std::vector<SDL_Event> sent;
    auto emit=[&](const SDL_Event &e) { sent.push_back(e); };
    auto input=[&](SDL_Event e) { if (!gate.consume(e)) emit(e); };
    auto button=[&](bool down, int code, int id=7) {
        SDL_Event e{};
        e.type=down ? SDL_EVENT_GAMEPAD_BUTTON_DOWN : SDL_EVENT_GAMEPAD_BUTTON_UP;
        e.gbutton.which=id;
        e.gbutton.button=code;
        e.gbutton.down=down;
        input(e);
    };
    auto move=[&](int axis, int value, int id=7) {
        SDL_Event e{};
        e.type=SDL_EVENT_GAMEPAD_AXIS_MOTION;
        e.gaxis.which=id;
        e.gaxis.axis=axis;
        e.gaxis.value=value;
        input(e);
    };
    button(true,SDL_GAMEPAD_BUTTON_GUIDE);
    button(false,SDL_GAMEPAD_BUTTON_GUIDE);
    move(255,123);
    button(true,255);
    assert(sent.empty());
    for (int i=0;i<SDL_GAMEPAD_AXIS_COUNT;++i) move(i,25000);
    button(true,SDL_GAMEPAD_BUTTON_SOUTH);
    assert(sent.size()==SDL_GAMEPAD_AXIS_COUNT+1);
    sent.clear();
    gate.route(true,emit);
    gate.route(true,emit);
    assert(sent.size()==SDL_GAMEPAD_AXIS_COUNT+1);
    assert(sent[0].type==SDL_EVENT_GAMEPAD_BUTTON_UP && !sent[0].gbutton.down);
    for (int i=0;i<SDL_GAMEPAD_AXIS_COUNT;++i) {
        auto &e=sent[i+1];
        assert(e.type==SDL_EVENT_GAMEPAD_AXIS_MOTION && e.gaxis.which==7);
        assert(e.gaxis.axis==i && e.gaxis.value==0);
    }
    sent.clear();
    button(false,SDL_GAMEPAD_BUTTON_SOUTH);
    button(true,SDL_GAMEPAD_BUTTON_EAST);
    move(0,0);
    move(0,-28000);
    gate.route(false,emit);
    button(true,SDL_GAMEPAD_BUTTON_EAST);
    button(false,SDL_GAMEPAD_BUTTON_EAST);
    move(0,-18000);
    move(0,125);
    assert(sent.empty());
    button(true,SDL_GAMEPAD_BUTTON_EAST);
    button(false,SDL_GAMEPAD_BUTTON_EAST);
    move(0,20000);
    assert(sent.size()==3);
    gate.route(true,emit);
    SDL_Event unplug{};
    unplug.type=SDL_EVENT_GAMEPAD_REMOVED;
    unplug.gdevice.which=7;
    input(unplug);
    gate.route(false,emit);
    sent.clear();
    move(0,12000);
    move(0,10000,8);
    gate.route(true,emit);
    assert(sent.size()==4 && sent[2].gaxis.which==7 && sent[3].gaxis.which==8);
    std::puts("PASS Guide, lower menu, releases, all axes, held input, hotplug, second device");
}

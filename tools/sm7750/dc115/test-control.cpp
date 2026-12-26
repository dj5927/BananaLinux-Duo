#include <cassert>
#include <cstdio>
#include <cstring>
#include <unistd.h>
#include <fcntl.h>
using Uint32=unsigned;
#define SDLCALL
struct SDL_Event { unsigned type; };
constexpr unsigned SDL_QUIT=0x100;
static int attempts=0;
static int SDL_PushEvent(SDL_Event *e) {
    assert(e->type==SDL_QUIT);
    return ++attempts==2;
}
static int SDL_AddTimer(unsigned, Uint32(*)(Uint32,void*),void*) { return 1; }
static bool banana_env(const char*,const char*) { return false; }
#include "control.h"
int main(){
    int p[2]; assert(pipe2(p,O_NONBLOCK)==0);
    dc_menu::Commands input;
    input.fd=p[0];
    auto send=[&](const char* text) {
        assert(write(p[1],text,strlen(text))==(ssize_t)strlen(text));
        return dc_menu::tick(25,&input);
    };
    assert(send("QUITX\nSAVE_STATE\nQUIT \nRESET\nQU")==25);
    assert(send("")==25 && attempts==0);
    assert(send("IT\n")==25 && attempts==1);
    assert(send("")==0 && attempts==2);
    puts("PASS fragmented quit, unrelated commands ignored, retry on busy SDL queue");
}

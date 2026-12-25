#include <SDL2/SDL.h>
#include <stdio.h>
#include <time.h>
static SDL_atomic_t frames;
static void write_block(void *ctx,Uint8 *buf,int bytes) {
    (void)ctx;
    SDL_memset(buf,0,bytes);
    SDL_AtomicAdd(&frames,bytes/4);
}
int main(void) {
    SDL_AudioSpec spec={.freq=44100,.channels=2,.format=AUDIO_S16SYS,.samples=512,.callback=write_block};
    if(SDL_Init(SDL_INIT_AUDIO)||SDL_OpenAudio(&spec,NULL)){
        fprintf(stderr,"%s\n",SDL_GetError());return 2;
    }
    SDL_PauseAudio(0);
    SDL_Delay(150);
    int start=SDL_AtomicGet(&frames);
    Uint32 t=SDL_GetTicks();
    clock_t cpu=clock();
    SDL_Delay(1000);
    int n=SDL_AtomicGet(&frames)-start;
    Uint32 dt=SDL_GetTicks()-t;
    double load=100.*(clock()-cpu)/CLOCKS_PER_SEC*1000/dt;
    printf("%s frames=%d ms=%u rate=%.2fx cpu=%.1f%%\n",SDL_GetCurrentAudioDriver(),n,dt,n/(44.1*dt),load);
    SDL_CloseAudio();
    SDL_Quit();
    return n>=35.*dt && n<=55.*dt ? 0 : 1;
}

#include "sndsdl.c"
#include <assert.h>
int (*g_loadsnd_pause)(int,unsigned int*,unsigned int*,unsigned int*);
void YabSetError(int code, const void *text) {
    fprintf(stderr,"SDL %d: %s\n",code,(const char*)text);
}
static SDL_atomic_t block;
static void capture(void *context, Uint8 *stream, int size) {
    SDL_AtomicSet(&block,size);
    SDL_memset(stream,0,size);
}
static void measure(int flexible) {
    SDL_AudioSpec request={0}, actual={0};
    request.freq=44100;
    request.format=AUDIO_S16SYS;
    request.channels=2;
    request.samples=512;
    request.callback=capture;
    SDL_AtomicSet(&block,0);
    assert(!SDL_OpenAudio(&request,flexible?&actual:NULL));
    SDL_PauseAudio(0);
    for(int i=0;i<200&&!SDL_AtomicGet(&block);i++) SDL_Delay(10);
    SDL_CloseAudio();
    int size=SDL_AtomicGet(&block);
    if(flexible) {
        assert(actual.freq==48000 && actual.format==AUDIO_F32SYS && actual.samples==4096);
        assert(size==32768);
        assert(actual.samples*3+735>7056);
    } else assert(size==2048);
    printf("PASS %s callback %d bytes\n",flexible?"previous":"fixed",size);
}
int main(void) {
    assert(!SDL_Init(SDL_INIT_AUDIO));
    measure(1);
    measure(0);
    assert(!SNDSDLInit_Stretch());
    SDL_Delay(100);
    SDL_PauseAudio(1);
    assert(soundprefill==2940 && soundbuffered<=soundbufsize);
    SNDSDLDeInit_Stretch();
    SDL_Quit();
    puts("PASS forced 48k float device, bounded Saturn buffer");
}

#include "sndsdl.c"
#include <assert.h>

int (*g_loadsnd_pause)(int,unsigned int*,unsigned int*,unsigned int*);
void YabSetError(int code, const void *text) {
    fprintf(stderr,"SDL %d: %s\n",code,(const char*)text);
}

int main(void) {
    assert(SDL_Init(SDL_INIT_AUDIO)==0);
    for (int i=0;i<4;i++) {
        soundprefill=13023;
        assert(SNDSDLInit_Stretch()==0);
        SDL_PauseAudio(1);
        SDL_LockAudio();
        assert(audiofmt.freq==44100 && audiofmt.channels==2 && audiofmt.samples==512);
        assert(audiofmt.format==AUDIO_S16SYS && audiofmt.size==2048 && g_loadsnd_pause);
        assert(soundprefill==2940 && soundbuffered<=soundbufsize);
        memset(stereodata16,0,soundbufsize);
        ResetStream();
        int16_t out[1024];
        for (int k=0;k<64;k++) {
            for (int n=0;n<512;n++) PushFrame(1000+k,-1000-k);
            MixAudio_Stretch(NULL,(Uint8*)out,sizeof out);
            assert(soundbuffered==2940*4);
            for(int n=0;n<512;n++){
                int idx=k*512+n-2940;
                int val=idx<0?0:1000+idx/512;
                assert(out[n*2]==val && out[n*2+1]==-val);
            }
        }
        SDL_UnlockAudio();
        SNDSDLDeInit_Stretch();
        assert(!g_loadsnd_pause && SDL_GetAudioStatus()==SDL_AUDIO_STOPPED);
    }
    SDL_Quit();
    puts("PASS 4 reopens, 131072 stereo frames, exact startup silence and wrap");
}

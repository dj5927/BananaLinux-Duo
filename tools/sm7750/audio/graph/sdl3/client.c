#define _POSIX_C_SOURCE 200809L
#include <SDL3/SDL.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#define CHECK(c) do { if(!(c)){fprintf(stderr,"%s: %s\n",#c,SDL_GetError());return 1;} } while(0)
static long long now(void){
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC,&t);
    return (long long)t.tv_sec*1000+t.tv_nsec/1000000;
}
static int pos;
static SDL_AtomicInt done;
static void feed(void *userdata, SDL_AudioStream *s,int need,int total){
    (void)userdata;(void)total;
    float samples[1024];
    while(need>0){
        int n=need>4096?512:need/8;
        if(!n){SDL_SetAtomicInt(&done,-1);return;}
        for(int i=0;i<n;i++){
            float v=pos>=9600?0.0f:((pos/24)%2?6000:-6000)/32768.0f;
            samples[2*i]=v;samples[2*i+1]=-v/2;pos++;
        }
        if(!SDL_PutAudioStreamData(s,samples,n*8)){SDL_SetAtomicInt(&done,-1);return;}
        need-=n*8;
    }
    if(pos>=9600+14400)SDL_SetAtomicInt(&done,1);
}
int main(int argc,char **argv){
    if(argc!=2 || (strcmp(argv[1],"480") && strcmp(argv[1],"960") && strcmp(argv[1],"1920")))return 2;
    long long start=now();
    CHECK(SDL_InitSubSystem(SDL_INIT_AUDIO));
    CHECK(!strcmp(SDL_GetCurrentAudioDriver(),"alsa"));
    CHECK(SDL_SetHint(SDL_HINT_AUDIO_DEVICE_SAMPLE_FRAMES,argv[1]));
    SDL_AudioSpec spec={.format=SDL_AUDIO_F32,.channels=2,.freq=48000};
    SDL_AudioStream *s=SDL_OpenAudioDeviceStream(SDL_AUDIO_DEVICE_DEFAULT_PLAYBACK,&spec,feed,NULL);
    CHECK(s);
    int frames=0;
    CHECK(SDL_GetAudioDeviceFormat(SDL_GetAudioStreamDevice(s),&spec,&frames));
    CHECK(SDL_ResumeAudioDevice(SDL_GetAudioStreamDevice(s)));
    long long ready=now();
    while(!SDL_GetAtomicInt(&done) && now()-ready<2000)SDL_Delay(2);
    CHECK(SDL_GetAtomicInt(&done)==1);
    long long drain=now();
    SDL_DestroyAudioStream(s);
    SDL_Quit();
    printf("SDL3 frames=%d init=%lld callback=%lld close=%lld ms\n",frames,ready-start,drain-ready,now()-drain);
}

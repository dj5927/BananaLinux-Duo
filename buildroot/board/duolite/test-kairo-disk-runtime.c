#include "libretro.h"
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
static const char *save,*systemdir;
static unsigned frames=0, audio_frames=0;
static bool env(unsigned cmd,void *data) {
 switch(cmd) {
 case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY: *(const char**)data=save;return true;
 case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY: *(const char**)data=systemdir;return true;
 case RETRO_ENVIRONMENT_SET_PIXEL_FORMAT: return *(enum retro_pixel_format*)data==RETRO_PIXEL_FORMAT_RGB565;
 case RETRO_ENVIRONMENT_SET_VARIABLES:
 case RETRO_ENVIRONMENT_SET_KEYBOARD_CALLBACK:
 case RETRO_ENVIRONMENT_SET_INPUT_DESCRIPTORS:
 case RETRO_ENVIRONMENT_SET_SYSTEM_AV_INFO:
 case RETRO_ENVIRONMENT_SET_GEOMETRY:return true;
 default:return false;
 }
}
static void video(const void *p,unsigned w,unsigned h,size_t pitch){if(p&&w&&h&&pitch)++frames;}
static void audio(int16_t l,int16_t r){++audio_frames;(void)l;(void)r;}
static size_t batch(const int16_t *p,size_t n){audio_frames+=n;(void)p;return n;}
static void poll(void){}
static int16_t input(unsigned port,unsigned d,unsigned i,unsigned id){return 0;}
#define FN(name,type) type name=(type)dlsym(dl,"retro_"#name);if(!name)return 2
typedef void(*env_t)(retro_environment_t);
typedef void(*video_t)(retro_video_refresh_t);
typedef void(*audio_t)(retro_audio_sample_t);
typedef void(*batch_t)(retro_audio_sample_batch_t);
typedef void(*poll_t)(retro_input_poll_t);
typedef void(*input_t)(retro_input_state_t);
typedef void(*void_t)(void);
typedef bool(*load_t)(const struct retro_game_info*);
typedef size_t(*size_t_fn)(void);
typedef size_t(*memsize_t)(unsigned);
typedef void*(*memdata_t)(unsigned);
typedef bool(*serialize_t)(void*,size_t);
typedef bool(*unserialize_t)(const void*,size_t);
int main(int n,char**a) {
 if(n!=5)return 1;
 save=a[3];systemdir=a[4];
 void *dl=dlopen(a[1],RTLD_NOW|RTLD_LOCAL);if(!dl){puts(dlerror());return 2;}
 FN(set_environment,env_t);FN(set_video_refresh,video_t);FN(set_audio_sample,audio_t);FN(set_audio_sample_batch,batch_t);
 FN(set_input_poll,poll_t);FN(set_input_state,input_t);FN(init,void_t);FN(run,void_t);FN(deinit,void_t);
 FN(load_game,load_t);FN(unload_game,void_t);FN(serialize_size,size_t_fn);FN(get_memory_size,memsize_t);FN(get_memory_data,memdata_t);
 FN(serialize,serialize_t);FN(unserialize,unserialize_t);
 set_environment(env);set_video_refresh(video);set_audio_sample(audio);set_audio_sample_batch(batch);set_input_poll(poll);set_input_state(input);init();
 unsigned char state[1]={0};
 if(serialize_size()!=0||get_memory_data(RETRO_MEMORY_SAVE_RAM)||get_memory_size(RETRO_MEMORY_SAVE_RAM)||serialize(state,1)||unserialize(state,1))return 3;
 struct retro_game_info game={.path=a[2]};
 bool loaded=load_game(&game);
 if(loaded){for(int i=0;i<3;i++)run(); if(serialize_size()!=0||serialize(state,1)||unserialize(state,1))return 4;unload_game();}
 deinit();dlclose(dl);
 printf("synthetic media load=%d video_callbacks=%u audio_frames=%u; no SRAM or savestates\n",loaded,frames,audio_frames);
 return 0;
}

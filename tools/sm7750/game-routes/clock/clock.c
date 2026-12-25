// SPDX-License-Identifier: MIT
#ifndef RATE
#define RATE 60
#endif
#if RATE != 50 && RATE != 60
#error Expected 50 or 60 Hz
#endif
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <time.h>
typedef void (*video_t)(const void*,unsigned,unsigned,size_t);
typedef size_t (*audio_t)(const int16_t*,size_t);
static video_t video;
static audio_t audio;
struct info {const char *name,*version,*ext;bool path,block;};
struct av {unsigned w,h,mw,mh;float aspect;double fps,rate;};
void retro_get_system_info(struct info*i){*i=(struct info){"Frame Clock","1","test",false,false};}
void retro_get_system_av_info(struct av*i){*i=(struct av){16,16,16,16,1,RATE,48000};}
void retro_set_environment(bool(*env)(unsigned,void*)){bool yes=true;env(18,&yes);}
void retro_set_video_refresh(video_t cb){video=cb;}
void retro_set_audio_sample_batch(audio_t cb){audio=cb;}
void retro_set_audio_sample(void(*cb)(int16_t,int16_t)){}
void retro_set_input_poll(void(*cb)(void)){}
void retro_set_input_state(int16_t(*cb)(unsigned,unsigned,unsigned,unsigned)){}
unsigned retro_api_version(void){return 1;}
bool retro_load_game(const void*g){return true;}
void retro_init(void){}
void retro_deinit(void){}
void retro_unload_game(void){}
unsigned retro_get_region(void){return 0;}
void retro_reset(void){}
void retro_set_controller_port_device(unsigned p,unsigned d){}
void retro_cheat_reset(void){}
void retro_cheat_set(unsigned i,bool e,const char*s){}
size_t retro_serialize_size(void){return 0;}
bool retro_serialize(void*p,size_t n){return false;}
bool retro_unserialize(const void*p,size_t n){return false;}
void *retro_get_memory_data(unsigned i){return NULL;}
size_t retro_get_memory_size(unsigned i){return 0;}
bool retro_load_game_special(unsigned id,const void*g,size_t n){return false;}
void retro_run(void){
 static int16_t pcm[1920],pixels[256];
 static unsigned f;
 if(f%RATE==0){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);
 fprintf(stderr,"CLOCK %u %ld.%09ld\n",f,t.tv_sec,t.tv_nsec);}
 audio(pcm,48000/RATE);video(pixels,16,16,32);++f;
}

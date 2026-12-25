/* Synthetic no-content libretro client. No input, saves or external assets. */
#include <libretro.h>
#include <string.h>
static retro_audio_sample_batch_t send_frames;
static retro_video_refresh_t video;
static int frame;
void retro_set_environment(retro_environment_t cb) {
    bool yes=true;
    cb(RETRO_ENVIRONMENT_SET_SUPPORT_NO_GAME,&yes);
}
void retro_set_video_refresh(retro_video_refresh_t cb){video=cb;}
void retro_set_audio_sample_batch(retro_audio_sample_batch_t cb){send_frames=cb;}
void retro_set_audio_sample(retro_audio_sample_t cb){(void)cb;}
void retro_set_input_poll(retro_input_poll_t cb){(void)cb;}
void retro_set_input_state(retro_input_state_t cb){(void)cb;}
void retro_set_controller_port_device(unsigned p,unsigned d){(void)p;(void)d;}
void retro_init(void){frame=0;}
void retro_deinit(void){}
unsigned retro_api_version(void){return RETRO_API_VERSION;}
void retro_get_system_info(struct retro_system_info *s){
    *s=(struct retro_system_info){"CueTest","1","cueprobe",false,false};
}
void retro_get_system_av_info(struct retro_system_av_info *s){
    *s=(struct retro_system_av_info){{64,64,64,64,1.0f},{60,48000}};
}
void retro_reset(void){frame=0;}
void retro_run(void){
    static uint16_t pixels[64*64];
    int16_t buf[1600]={0};
    if(frame>=12 && frame<24){
        for(unsigned i=0;i<800;i++){
            buf[i*2]=((frame*800+i)/24)%2 ? 6000 : -6000;
            buf[i*2+1]=-buf[i*2]/2;
        }
    }
    send_frames(buf,800);
    video(pixels,64,64,128);
    frame++;
}
size_t retro_serialize_size(void){return 0;}
bool retro_serialize(void *d,size_t n){(void)d;(void)n;return false;}
bool retro_unserialize(const void *d,size_t n){(void)d;(void)n;return false;}
void retro_cheat_reset(void){}
void retro_cheat_set(unsigned i,bool e,const char *s){(void)i;(void)e;(void)s;}
bool retro_load_game(const struct retro_game_info *g){return g==NULL;}
bool retro_load_game_special(unsigned t,const struct retro_game_info *g,size_t n){(void)t;(void)g;(void)n;return false;}
void retro_unload_game(void){}
unsigned retro_get_region(void){return RETRO_REGION_NTSC;}
void *retro_get_memory_data(unsigned i){(void)i;return NULL;}
size_t retro_get_memory_size(unsigned i){(void)i;return 0;}

/* No ROM, graphics context, device or service. ABI/init/deinit only. */
#include <dlfcn.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdarg.h>
#include <string.h>
#include "libretro.h"
static const char *sysdir, *savedir;
static unsigned options, descriptors, system_calls, save_calls;
static void fail(const char *msg) { fprintf(stderr,"FAIL: %s\n",msg); exit(1); }
static void logger(enum retro_log_level level,const char *fmt,...) {
    (void)level; va_list a; va_start(a,fmt); vfprintf(stderr,fmt,a); va_end(a);
}
static bool env(unsigned cmd,void *data) {
    switch(cmd) {
    case RETRO_ENVIRONMENT_GET_LOG_INTERFACE: ((struct retro_log_callback*)data)->log=logger; return true;
    case RETRO_ENVIRONMENT_GET_CORE_OPTIONS_VERSION: *(unsigned*)data=0; return true;
    case RETRO_ENVIRONMENT_SET_VARIABLES: {
        const struct retro_variable *v=data;
        for(;v&&v->key;v++) if(v->value&&strncmp(v->key,"ppsspp_",7)==0) options++;
        return true;
    }
    case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY: *(const char**)data=sysdir; system_calls++; return true;
    case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY: *(const char**)data=savedir; save_calls++; return true;
    case RETRO_ENVIRONMENT_SET_INPUT_DESCRIPTORS: {
        const struct retro_input_descriptor *d=data;
        for(;d&&d->description;d++) descriptors++;
        return true;
    }
    case RETRO_ENVIRONMENT_SET_CONTROLLER_INFO: return true;
    case RETRO_ENVIRONMENT_SET_HW_RENDER: fail("unexpected graphics context without ROM"); return false;
    default: return false;
    }
}
static void video(const void *p,unsigned w,unsigned h,size_t pitch) {(void)p;(void)w;(void)h;(void)pitch;fail("unexpected video");}
static void audio(int16_t a,int16_t b){(void)a;(void)b;fail("unexpected audio");}
static size_t batch(const int16_t *p,size_t n){(void)p;(void)n;fail("unexpected audio batch");return 0;}
static void poll(void){}
static int16_t input(unsigned p,unsigned d,unsigned i,unsigned id){(void)p;(void)d;(void)i;(void)id;return 0;}
#define CALL(name,type) type name=(type)dlsym(dl,#name); if(!name) fail(#name)
typedef unsigned (*api_t)(void);
typedef void (*info_t)(struct retro_system_info*);
typedef void (*env_t)(retro_environment_t);
typedef void (*video_t)(retro_video_refresh_t);
typedef void (*audio_t)(retro_audio_sample_t);
typedef void (*batch_t)(retro_audio_sample_batch_t);
typedef void (*poll_t)(retro_input_poll_t);
typedef void (*input_t)(retro_input_state_t);
typedef void (*void_t)(void);
int main(int argc,char **argv) {
    if(argc!=4) fail("arguments core system save");
    sysdir=argv[2]; savedir=argv[3];
    void *dl=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);if(!dl)fail(dlerror());
    const char *required[]={"retro_run","retro_reset","retro_load_game","retro_unload_game","retro_get_system_av_info","retro_get_region","retro_get_memory_data","retro_get_memory_size","retro_serialize","retro_unserialize","retro_serialize_size","retro_set_controller_port_device"};
    for(size_t n=0;n<sizeof(required)/sizeof(*required);n++) if(!dlsym(dl,required[n]))fail(required[n]);
    CALL(retro_api_version,api_t);CALL(retro_get_system_info,info_t);
    CALL(retro_set_environment,env_t);CALL(retro_set_video_refresh,video_t);
    CALL(retro_set_audio_sample,audio_t);CALL(retro_set_audio_sample_batch,batch_t);
    CALL(retro_set_input_poll,poll_t);CALL(retro_set_input_state,input_t);
    CALL(retro_init,void_t);CALL(retro_deinit,void_t);
    if(retro_api_version()!=RETRO_API_VERSION) fail("ABI");
    struct retro_system_info i={0};retro_get_system_info(&i);
    if(!i.library_name||strcmp(i.library_name,"PPSSPP")||!i.library_version||strcmp(i.library_version,"v2.0.2-facf1f4")||!i.need_fullpath||!i.valid_extensions||strcmp(i.valid_extensions,"elf|iso|cso|prx|pbp|chd"))fail("metadata");
    retro_set_environment(env);retro_set_video_refresh(video);retro_set_audio_sample(audio);
    retro_set_audio_sample_batch(batch);retro_set_input_poll(poll);retro_set_input_state(input);
    retro_init();retro_deinit();
    if(!options||descriptors<12||!system_calls||!save_calls)fail("init callback coverage");
    printf("PASS PPSSPP %s ABI=%u extensions=%s options=%u descriptors=%u system=%u save=%u no-ROM/no-context init/deinit\n",i.library_version,retro_api_version(),i.valid_extensions,options,descriptors,system_calls,save_calls);
    if(dlclose(dl))fail("dlclose");
    return 0;
}

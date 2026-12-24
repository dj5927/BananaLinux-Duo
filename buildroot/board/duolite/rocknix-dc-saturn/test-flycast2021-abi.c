#include <assert.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
#include <dlfcn.h>
#include "libretro.h"
static unsigned options=0,controller=0,pixel=0,keyboard=0,hw=0;
static const char* bios; static const char* saves;
static const char* platform; static struct retro_disk_control_callback disk;
static void logger(enum retro_log_level level,const char *fmt,...) {
    (void)level; va_list ap; va_start(ap,fmt); vfprintf(stderr,fmt,ap); va_end(ap);
}
static bool environment(unsigned cmd,void* p) {
    switch(cmd) {
    case RETRO_ENVIRONMENT_GET_LOG_INTERFACE: ((struct retro_log_callback*)p)->log=logger; return true;
    case RETRO_ENVIRONMENT_GET_CORE_OPTIONS_VERSION: *(unsigned*)p=0;return true;
    case RETRO_ENVIRONMENT_SET_VARIABLES: {
        struct retro_variable* v=p; for(;v&&v->key;v++) {assert(!strncmp(v->key,"flycast2021_",12));++options;}return true;
    }
    case RETRO_ENVIRONMENT_GET_VARIABLE: {
        struct retro_variable* v=p;
        if(!strcmp(v->key,"flycast2021_system") && platform) {v->value=platform;return true;}
        return false;
    }
    case RETRO_ENVIRONMENT_SET_DISK_CONTROL_INTERFACE: disk=*(struct retro_disk_control_callback*)p;return true;
    case RETRO_ENVIRONMENT_SET_CONTROLLER_INFO: ++controller;return true;
    case RETRO_ENVIRONMENT_SET_PIXEL_FORMAT: assert(*(unsigned*)p==RETRO_PIXEL_FORMAT_XRGB8888);++pixel;return true;
    case RETRO_ENVIRONMENT_SET_KEYBOARD_CALLBACK: ++keyboard;return true;
    case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY: *(const char**)p=bios;return bios!=NULL;
    case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY: *(const char**)p=saves;return saves!=NULL;
    case RETRO_ENVIRONMENT_GET_PREFERRED_HW_RENDER: *(unsigned*)p=RETRO_HW_CONTEXT_OPENGLES2;return true;
    case RETRO_ENVIRONMENT_SET_HW_RENDER: {
        struct retro_hw_render_callback* v=p;
        assert(v->context_type==RETRO_HW_CONTEXT_OPENGLES2 && v->context_reset && v->context_destroy && v->depth);
        ++hw;return false; // deliberately deny: no GPU or ROM is accessed
    }
    default:return false;
    }
}
int main(int argc,char** argv) {
    assert(argc==4);void* lib=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);
    if(!lib){fprintf(stderr,"dlopen: %s\n",dlerror());return 1;}
    unsigned(*api)(void)=dlsym(lib,"retro_api_version");
    void(*env)(retro_environment_t)=dlsym(lib,"retro_set_environment");
    void(*info)(struct retro_system_info*)=dlsym(lib,"retro_get_system_info");
    void(*init)(void)=dlsym(lib,"retro_init");
    void(*deinit)(void)=dlsym(lib,"retro_deinit");
    assert(api&&env&&info&&init&&deinit);
    assert(api()==RETRO_API_VERSION);
    struct retro_system_info s={0};info(&s);
    assert(!strcmp(s.library_name,"Flycast")&&strstr(s.library_version,"603814c")&&s.need_fullpath&&s.block_extract);
    assert(!strcmp(s.valid_extensions,"chd|cdi|elf|cue|gdi|m3u"));
    bool(*load)(const struct retro_game_info*)=dlsym(lib,"retro_load_game");
    assert(load);
    env(environment);init();assert(options>20&&controller==1&&pixel==1&&keyboard==1);
    struct retro_game_info game={0};game.path="/no-real-ROM.chd";
    bios=argv[2];saves=NULL;
    assert(!load(&game)&&hw==0);
    saves=bios;
    assert(!load(&game)&&hw==0);
    saves=argv[3];
    // Reject arcade direct paths, mixed-case extensions and non-Dreamcast
    // persisted system override before any hardware context negotiation.
    const char* rejected[]={"/no.7z","/no.ZiP","/no.dat","/no.BIN","/no.lst","/no.iso"};
    for(unsigned i=0;i<sizeof(rejected)/sizeof(rejected[0]);++i) {
        game.path=rejected[i];assert(!load(&game)&&hw==0);
    }
    game.path="/no-real-ROM.chd";platform="naomi";assert(!load(&game)&&hw==0);
    platform="atomiswave";assert(!load(&game)&&hw==0);platform="dreamcast";
    assert(disk.add_image_index&&disk.replace_image_index&&disk.add_image_index());
    game.path="/no.zip";assert(!disk.replace_image_index(0,&game));
    game.path="/no.m3u";assert(!disk.replace_image_index(0,&game));
    game.path="/no.CUE";assert(disk.replace_image_index(0,&game));
    // Actual playlist reader must reject mixed Dreamcast+arcade playlists,
    // empty lines and partial list must not leak into subsequent load.
    char list[4096];assert(snprintf(list,sizeof(list),"%s/synthetic.m3u",saves)>0);
    FILE* fp=fopen(list,"w");assert(fp);fputs("# synthetic only\n\nno-real.CHD\nno-real.ZIP\n",fp);assert(!fclose(fp));
    game.path=list;assert(!load(&game)&&hw==0);assert(!remove(list));
    assert(disk.get_num_images&&disk.get_num_images()==0);
    game.path="/no-real-ROM.chd";
    assert(!load(&game)&&hw>0);
    puts("PASS Dreamcast-only: arcade formats/system overrides and mixed M3U/disk swaps rejected");
    deinit();
    printf("PASS actual GLES2 context request refused safely before emulation, missing/equal profile refuses before GL; requests=%u\n",hw);
    printf("PASS Flycast %s API=%u extensions=%s option_count=%u controller=%u pixel=%u keyboard=%u\n",
      s.library_version,api(),s.valid_extensions,options,controller,pixel,keyboard);
    dlclose(lib);
}

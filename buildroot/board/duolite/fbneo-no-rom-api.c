/* SPDX-License-Identifier: GPL-3.0-or-later */
/* Package-only ABI probe; no content loaded. */
#include <dlfcn.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
#include "libretro.h"

static unsigned registrations;
static void logmsg(enum retro_log_level level, const char *format, ...) {
    if (level < RETRO_LOG_INFO) return;
    va_list args;
    va_start(args,format);
    vfprintf(stderr,format,args);
    va_end(args);
}

static bool env(unsigned cmd, void *arg) {
    switch (cmd) {
        case RETRO_ENVIRONMENT_GET_LOG_INTERFACE:
            ((struct retro_log_callback *)arg)->log = logmsg;
            return true;
        case RETRO_ENVIRONMENT_GET_LANGUAGE:
            *(unsigned *)arg = RETRO_LANGUAGE_ENGLISH;
            return true;
        case RETRO_ENVIRONMENT_SET_SUBSYSTEM_INFO:
            ++registrations;
            return true;
        case RETRO_ENVIRONMENT_GET_SAVESTATE_CONTEXT:
            if (arg) *(unsigned *)arg = RETRO_SAVESTATE_CONTEXT_NORMAL;
            return true;
        default:
            return false;
    }
}

int main(int n, char **args) {
    if (n != 3) return 64;
    void *core = dlopen(args[1],RTLD_NOW|RTLD_LOCAL);
    if (!core) {
        fprintf(stderr,"dlopen: %s\n",dlerror());
        return 1;
    }
    const char *api[] = {
        "retro_set_environment","retro_set_video_refresh","retro_set_audio_sample",
        "retro_set_audio_sample_batch","retro_set_input_poll","retro_set_input_state",
        "retro_init","retro_deinit","retro_api_version","retro_get_system_info",
        "retro_get_system_av_info","retro_set_controller_port_device","retro_reset",
        "retro_run","retro_serialize_size","retro_serialize","retro_unserialize",
        "retro_cheat_reset","retro_cheat_set","retro_load_game","retro_load_game_special",
        "retro_unload_game","retro_get_region","retro_get_memory_data","retro_get_memory_size"
    };
    for (unsigned i=0;i<sizeof(api)/sizeof(api[0]);++i) {
        if (!dlsym(core,api[i])) {
            fprintf(stderr,"missing: %s\n",api[i]);
            return 2;
        }
    }
    unsigned (*v)(void)=dlsym(core,"retro_api_version");
    if (v()!=RETRO_API_VERSION) return 3;
    struct retro_system_info info={0};
    void (*infofn)(struct retro_system_info*)=dlsym(core,"retro_get_system_info");
    infofn(&info);
    if (!info.library_name || !strstr(info.library_name,"Neo") || !info.library_version ||
        !strstr(info.library_version,args[2]) || !info.valid_extensions ||
        !strstr(info.valid_extensions,"zip") || !info.need_fullpath || !info.block_extract) {
        fprintf(stderr,"Unexpected core identity. Got %s %s\n",info.library_name,info.library_version);
        return 4;
    }
    void (*setenvfn)(retro_environment_t) = dlsym(core,"retro_set_environment");
    setenvfn(env);
    if (registrations!=1) return 5;
    void (*init)(void)=dlsym(core,"retro_init"), (*deinit)(void)=dlsym(core,"retro_deinit");
    init();
    deinit();
    printf("PASS AArch64 QEMU %s %s extensions=%s libretro=%u exported_api=%zu init/deinit=yes no-ROM\n",
           info.library_name,info.library_version,info.valid_extensions,v(),sizeof(api)/sizeof(api[0]));
    dlclose(core);
    return 0;
}

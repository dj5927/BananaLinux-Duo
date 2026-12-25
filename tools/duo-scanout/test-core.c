/* SPDX-License-Identifier: MIT
 * Offline ABI check for a reviewed, locally built libretro core. No content. */
#include <dlfcn.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>

struct info {
    const char *name, *version, *extensions;
    bool need_fullpath, block_extract;
};

int main(int argc, char **argv)
{
    if (argc != 2) return 2;
    void *core = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
    if (!core) { fprintf(stderr, "%s\n", dlerror()); return 3; }
    const char *required[] = {
        "retro_init", "retro_deinit", "retro_get_system_info", "retro_api_version",
        "retro_set_environment", "retro_set_video_refresh", "retro_set_audio_sample",
        "retro_set_audio_sample_batch", "retro_set_input_poll", "retro_set_input_state",
        "retro_get_system_av_info", "retro_set_controller_port_device", "retro_reset",
        "retro_run", "retro_serialize_size", "retro_serialize", "retro_unserialize",
        "retro_cheat_reset", "retro_cheat_set", "retro_load_game", "retro_load_game_special",
        "retro_unload_game", "retro_get_region", "retro_get_memory_data", "retro_get_memory_size"
    };
    for (size_t i=0; i<sizeof required / sizeof *required; i++)
        if (!dlsym(core, required[i])) {
            fprintf(stderr, "missing %s\n", required[i]);
            return 4;
        }
    unsigned (*version)(void) = dlsym(core, "retro_api_version");
    void (*get)(struct info *) = dlsym(core, "retro_get_system_info");
    struct info s = {0};
    if (version() != 1) return 5;
    get(&s);
    if (!s.name || !*s.name || !s.version || !s.extensions) return 6;
    printf("API 1: %s %s, %s\n", s.name, s.version, s.extensions);
    return dlclose(core) == 0 ? 0 : 7;
}

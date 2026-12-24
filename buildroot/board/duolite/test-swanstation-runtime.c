#include <assert.h>
#include <dlfcn.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "libretro.h"

#define SYM(type, var, name) type var = (type)dlsym(dl, name); if (!var) fatal(name)
typedef unsigned (*get_api_t)(void);
typedef void (*get_info_t)(struct retro_system_info *);
typedef void (*set_env_t)(retro_environment_t);
typedef void (*set_video_t)(retro_video_refresh_t);
typedef void (*set_audio_t)(retro_audio_sample_t);
typedef void (*set_samples_t)(retro_audio_sample_batch_t);
typedef void (*set_poll_t)(retro_input_poll_t);
typedef void (*set_input_t)(retro_input_state_t);
typedef void (*run_t)(void);
static void fatal(const char *error)
{
    fprintf(stderr, "ROM-free check: %s\n", error);
    exit(1);
}

static bool contains_extension(const char *list, const char *ext)
{
    size_t size = strlen(ext);
    while (*list) {
        size_t n = strcspn(list, "|");
        if (n == size && !memcmp(list, ext, size)) return true;
        list += n;
        if (*list == '|') ++list;
    }
    return false;
}

// No files or BIOS provided; intentionally do not call retro_load_game.
static bool software_only = false, libretro_one = false;
static bool env_cb(unsigned cmd, void *data)
{
    switch (cmd) {
      case RETRO_ENVIRONMENT_SET_PIXEL_FORMAT:
      case RETRO_ENVIRONMENT_SET_SUPPORT_NO_GAME:
      case RETRO_ENVIRONMENT_SET_INPUT_DESCRIPTORS:
      case RETRO_ENVIRONMENT_SET_CONTROLLER_INFO:
      case RETRO_ENVIRONMENT_SET_PERFORMANCE_LEVEL:
        return true;
      case RETRO_ENVIRONMENT_SET_VARIABLES: {
        const struct retro_variable *v = data;
        for (; v && v->key; ++v) {
          if (!strcmp(v->key, "swanstation_MemoryCards_Card1Type"))
            libretro_one = v->value && strstr(v->value, "; Libretro") && !strchr(v->value, '|');
          if (strcmp(v->key, "swanstation_GPU_Renderer")) continue;
          software_only = (v->value && strstr(v->value, "; Software") &&
                           !strstr(v->value, "Hardware") && !strchr(v->value, '|'));
        }
        return true;
      }
      case RETRO_ENVIRONMENT_SET_HW_RENDER: fatal("unexpected hardware request");
      case RETRO_ENVIRONMENT_GET_CAN_DUPE: *(bool *)data = true; return true;
      case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY:
      case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY:
        *(const char **)data = "."; return true;
      case RETRO_ENVIRONMENT_GET_CORE_OPTIONS_VERSION: *(unsigned *)data = 0; return true;
      default: return false;
    }
}
static void video_cb(const void *data, unsigned w, unsigned h, size_t pitch)
{ (void)data; (void)w; (void)h; (void)pitch; }
static void audio_cb(int16_t l, int16_t r) { (void)l; (void)r; }
static size_t samples_cb(const int16_t *data, size_t n) { (void)data; return n; }
static void poll_cb(void) {}
static int16_t input_cb(unsigned p, unsigned d, unsigned i, unsigned id)
{ (void)p; (void)d; (void)i; (void)id; return 0; }

int main(int argc, char **argv)
{
    if (argc < 4) fatal("expected core path, name, and extension(s)");
    void *dl = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
    if (!dl) fatal(dlerror());
    const char *api[] = {"retro_run","retro_reset","retro_load_game","retro_unload_game",
        "retro_get_system_av_info","retro_get_region","retro_get_memory_data","retro_get_memory_size",
        "retro_serialize","retro_unserialize","retro_serialize_size"};
    for (size_t n = 0; n < sizeof(api)/sizeof(*api); ++n)
        if (!dlsym(dl, api[n])) fatal(api[n]);
    SYM(get_api_t, get_api, "retro_api_version");
    SYM(get_info_t, get_info, "retro_get_system_info");
    SYM(set_env_t, set_env, "retro_set_environment");
    SYM(set_video_t, set_video, "retro_set_video_refresh");
    SYM(set_audio_t, set_audio, "retro_set_audio_sample");
    SYM(set_samples_t, set_samples, "retro_set_audio_sample_batch");
    SYM(set_poll_t, set_poll, "retro_set_input_poll");
    SYM(set_input_t, set_input, "retro_set_input_state");
    SYM(run_t, init, "retro_init");
    SYM(run_t, deinit, "retro_deinit");
    if (get_api() != RETRO_API_VERSION) fatal("unexpected libretro ABI");
    struct retro_system_info info = {0};
    get_info(&info);
    if (!info.library_name || !strstr(info.library_name, argv[2]) ||
        !info.library_version || !*info.library_version || !info.valid_extensions) fatal("incorrect system metadata");
    for (int a = 3; a < argc; ++a)
        if (!contains_extension(info.valid_extensions, argv[a])) fatal(argv[a]);
    set_env(env_cb);
    set_video(video_cb);
    set_audio(audio_cb);
    set_samples(samples_cb);
    set_poll(poll_cb);
    set_input(input_cb);
    init();
    if (!software_only) fatal("GPU renderer option is not software only");
    if (!libretro_one) fatal("Slot1 not exclusively Libretro");
    deinit();
    puts("PASS supplied only Software renderer and Libretro first memory-card slot");
    printf("PASS API=%u name=%s version=%s extensions=%s, no ROM/BIOS\n", RETRO_API_VERSION,
           info.library_name, info.library_version, info.valid_extensions);
    if (dlclose(dl)) fatal(dlerror());
    return 0;
}

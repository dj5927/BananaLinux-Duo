#pragma once
#include <stdint.h>
struct snd_pcm_t { unsigned channels; bool anchor=false; };
using snd_pcm_sframes_t = long;
using snd_pcm_uframes_t = unsigned long;
enum { SND_PCM_STREAM_PLAYBACK, SND_PCM_NONBLOCK, SND_PCM_FORMAT_S16_LE, SND_PCM_ACCESS_RW_INTERLEAVED };
enum { SND_PCM_STATE_PREPARED, SND_PCM_STATE_SUSPENDED, SND_PCM_STATE_XRUN, SND_PCM_STATE_DISCONNECTED };
int snd_pcm_open(snd_pcm_t**, const char*, int, int);
int snd_pcm_set_params(snd_pcm_t*, int, int, unsigned, unsigned, int, unsigned);
int snd_config_update_free_global();
int snd_pcm_state(snd_pcm_t*);
int snd_pcm_prepare(snd_pcm_t*);
int snd_pcm_drop(snd_pcm_t*);
int snd_pcm_hw_free(snd_pcm_t*);
int snd_pcm_close(snd_pcm_t*);
int snd_pcm_wait(snd_pcm_t*, int);
int snd_pcm_recover(snd_pcm_t*, int, int);
snd_pcm_sframes_t snd_pcm_writei(snd_pcm_t*, const void*, snd_pcm_uframes_t);

enum { SND_PCM_TYPE_DMIX=77 };
int snd_pcm_type(snd_pcm_t*);
int snd_pcm_get_params(snd_pcm_t*,snd_pcm_uframes_t*,snd_pcm_uframes_t*);

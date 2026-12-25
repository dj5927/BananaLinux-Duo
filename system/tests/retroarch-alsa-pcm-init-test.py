#!/usr/bin/env python3
"""Compile actual pinned/patched RetroArch ALSA functions with fault injection.

Pass its already patched source tree; no device, audio playback or RA launch.
"""
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(sys.argv[1]).resolve(strict=True)
common = (root / 'audio/common/alsa.c').read_text()
driver = (root / 'audio/drivers/alsa.c').read_text()
init = common[common.index('int alsa_init_pcm('):common.index('\nvoid alsa_free_pcm(')]
avail = driver[driver.index('static size_t alsa_write_avail('):driver.index('\nstatic size_t alsa_buffer_size(')]
stub = r'''
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/types.h>
typedef int snd_pcm_format_t, snd_pcm_stream_t, snd_pcm_hw_params_t, snd_pcm_sw_params_t;
typedef unsigned long snd_pcm_uframes_t;
typedef long snd_pcm_sframes_t;
typedef struct { int valid; } snd_pcm_t;
typedef struct { size_t buffer_size, period_size; snd_pcm_uframes_t period_frames; unsigned frame_bits; bool has_float, can_pause; } alsa_stream_info_t;
typedef struct { snd_pcm_t *pcm; alsa_stream_info_t stream_info; bool nonblock, is_paused; } alsa_t;
enum { SND_PCM_FORMAT_FLOAT, SND_PCM_FORMAT_S16, SND_PCM_ACCESS_RW_INTERLEAVED };
#define RARCH_DBG(...) ((void)0)
#define RARCH_ERR(...) ((void)0)
#define RARCH_LOG(...) ((void)0)
#define RARCH_WARN(...) ((void)0)
static int fault, closed, hw_freed, sw_freed, queried, convert;
static snd_pcm_t opened = {1};
static int hw, sw;
static int snd_pcm_open(snd_pcm_t **pcm, const char *name, int stream, int mode) { *pcm=&opened; return 0; }
static int snd_pcm_hw_params_malloc(snd_pcm_hw_params_t **p) { *p=&hw; return 0; }
static int snd_pcm_sw_params_malloc(snd_pcm_sw_params_t **p) { *p=&sw; return 0; }
static void snd_pcm_hw_params_free(snd_pcm_hw_params_t *p) { assert(p==&hw); ++hw_freed; }
static void snd_pcm_sw_params_free(snd_pcm_sw_params_t *p) { assert(p==&sw); ++sw_freed; }
static void alsa_free_pcm(snd_pcm_t *p) { assert(p==&opened); ++closed; }
#define snd_pcm_hw_params_any(...) 0
#define snd_pcm_hw_params_test_format(...) -EINVAL
#define snd_pcm_hw_params_set_access(...) 0
#define snd_pcm_format_physical_width(...) 16
#define snd_pcm_hw_params_set_format(...) 0
#define snd_pcm_hw_params_set_channels(...) 0
#define snd_pcm_hw_params_set_rate_resample(...) 0
#define snd_pcm_hw_params_set_rate_near(...) 0
#define snd_pcm_hw_params_set_buffer_time_near(...) (fault==1 ? -EINVAL : 0)
#define snd_pcm_hw_params_set_periods_near(...) 0
#define snd_pcm_hw_params(...) 0
static int snd_pcm_hw_params_get_period_size(snd_pcm_hw_params_t *p, snd_pcm_uframes_t *frames, void *d) { *frames=16; return 0; }
#define snd_pcm_hw_params_get_period_size_min(...) -EINVAL
static int snd_pcm_hw_params_get_buffer_size(snd_pcm_hw_params_t *p, snd_pcm_uframes_t *frames) { *frames=64; return 0; }
#define snd_pcm_hw_params_get_buffer_size_max(...) -EINVAL
static ssize_t snd_pcm_frames_to_bytes(snd_pcm_t *pcm, snd_pcm_sframes_t frames) {
    assert(pcm==&opened); ++convert;
    if ((fault==2 && convert==1) || (fault==3 && convert==2)) return -EIO;
    if (fault==4 && convert==1) return 0;
    return 4*frames;
}
#define snd_pcm_hw_params_can_pause(...) 1
#define snd_pcm_sw_params_current(...) 0
#define snd_pcm_sw_params_set_start_threshold(...) 0
#define snd_pcm_sw_params(...) 0
static snd_pcm_sframes_t snd_pcm_avail(snd_pcm_t *pcm) { assert(pcm==&opened); ++queried; return 8; }
#define FRAMES_TO_BYTES(frames, frame_bits) ((frames) * frame_bits / 8)
'''
main = r'''
int main(void) {
    unsigned rate;
    alsa_t a = {0};
    int rc;
    for (fault=1; fault<=4; ++fault) {
        a=(alsa_t){0}; closed=hw_freed=sw_freed=convert=queried=0;
        rc=alsa_init_pcm(&a.pcm,"test",0,48000,64,2,&a.stream_info,&rate,0);
        if (rc>=0 || a.pcm || closed!=1 || hw_freed!=1 || sw_freed!=0) {
            fprintf(stderr,"fault %d escaped: rc=%d pcm=%p close=%d hw=%d sw=%d\n",fault,rc,(void*)a.pcm,closed,hw_freed,sw_freed);
            return 1;
        }
        assert(rc==(fault==1 || fault==4 ? -EINVAL : -EIO));
        assert(alsa_write_avail(&a)==0 && queried==0);
    }
    fault=0; a=(alsa_t){0}; closed=hw_freed=sw_freed=convert=queried=0;
    rc=alsa_init_pcm(&a.pcm,"test",0,48000,64,2,&a.stream_info,&rate,0);
    assert(rc==0 && a.pcm==&opened && closed==0 && hw_freed==1 && sw_freed==1);
    assert(a.stream_info.period_size==64 && a.stream_info.buffer_size==256);
    assert(alsa_write_avail(&a)==32 && queried==1 && alsa_write_avail(NULL)==0 && queried==1);
    puts("PASS actual PCM init: buffer-time error, signed period/buffer errors, zero conversion, null availability, normal PCM");
    return 0;
}
'''
with tempfile.TemporaryDirectory(prefix='retroarch-alsa-init-') as td:
    directory = Path(td)
    src = directory / 'test.c'
    src.write_text(stub + init + avail + main)
    subprocess.run(['cc','-std=c11','-Werror=implicit-function-declaration',str(src),'-o',str(directory/'test')],check=True)
    subprocess.run([str(directory/'test')],check=True)

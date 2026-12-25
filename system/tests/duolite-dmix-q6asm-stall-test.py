#!/usr/bin/env python3
"""Execute pinned ALSA dmix / kernel Q6ASM pointer functions without real PCM.

Supply the exact extracted ALSA and Linux recipe source directories. This is a
source mechanism reproduction, not a physical DSP or speaker test.
"""
import hashlib
from pathlib import Path
import os
import subprocess
import sys
import tempfile

alsa, kernel = map(Path, sys.argv[1:3])
repo = Path(__file__).resolve().parents[2]


def extract(path, signature):
    text = path.read_text()
    i = text.index(signature)
    brace = text.index("{", i)
    depth = 1
    end = brace + 1
    while depth:
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    result = text[i:end]
    print(path.name, signature, hashlib.sha256(result.encode()).hexdigest())
    return result


defs = r"""
#include <assert.h>
#include <errno.h>
#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "duolite-hardware.h"
typedef unsigned long snd_pcm_uframes_t;
typedef long snd_pcm_sframes_t;
typedef struct {int placeholder;} snd_pcm_channel_area_t;
typedef struct snd_pcm {void *private_data; snd_pcm_uframes_t boundary,buffer_size;} snd_pcm_t;
typedef struct {
    snd_pcm_uframes_t appl_ptr,last_appl_ptr,slave_appl_ptr,slave_hw_ptr,
        slave_boundary,slave_buffer_size,slave_period_size;
    snd_pcm_t *spcm;
} snd_pcm_direct_t;
static unsigned long mixed;
static snd_pcm_channel_area_t area;
static const snd_pcm_channel_area_t *snd_pcm_mmap_areas(snd_pcm_t *pcm) {return &area;}
static void dmix_down_sem(snd_pcm_direct_t *d) {}
static void dmix_up_sem(snd_pcm_direct_t *d) {}
static void mix_areas(snd_pcm_direct_t *d,const snd_pcm_channel_area_t *src,
    const snd_pcm_channel_area_t *dst,snd_pcm_uframes_t a,snd_pcm_uframes_t b,
    snd_pcm_uframes_t count) {mixed+=count;}
enum {SNDRV_PCM_STREAM_PLAYBACK,Q6ASM_STREAM_RUNNING,SNDRV_PCM_INFO_NO_REWINDS=4};
struct snd_soc_component {void *dev;};
struct q6asm_dai_rtd {int state,stream_id,pcm_count; void *audio_client; snd_pcm_uframes_t queue_ptr;};
struct snd_pcm_mmap_control {snd_pcm_uframes_t appl_ptr;};
struct snd_pcm_runtime {
    void *private_data; struct snd_pcm_mmap_control *control;
    snd_pcm_uframes_t period_size,boundary,buffer_size;
    unsigned info;
};
struct snd_pcm_substream;
struct snd_pcm_ops {int (*ack)(struct snd_pcm_substream *);};
struct snd_pcm_substream {struct snd_pcm_runtime *runtime;struct snd_pcm_ops *ops;int stream;};
static int queued;
static int q6asm_write_async(void *client,int id,int count,int a,int b,int c) {++queued;return 0;}
#define dev_err(...) ((void)0)
#define __snd_pcm_xrun(...) ((void)0)
#define trace_applptr(...) ((void)0)
"""
local = alsa / "src/pcm/pcm_local.h"
dmix = alsa / "src/pcm/pcm_dmix.c"
q6 = kernel / "sound/soc/qcom/qdsp6/q6asm-dai.c"
pcm = kernel / "sound/core/pcm_lib.c"
hw = alsa / "src/pcm/pcm_hw.c"
funcs = [
    extract(local, "static inline snd_pcm_sframes_t pcm_frame_diff("),
    extract(local, "static inline snd_pcm_sframes_t pcm_frame_diff2("),
    extract(dmix, "static void snd_pcm_dmix_sync_area("),
    extract(q6, "static int q6asm_dai_ack("),
    extract(pcm, "int pcm_lib_apply_appl_ptr("),
]
assert "SNDRV_PCM_IOCTL_WRITEI_FRAMES" in extract(hw, "static snd_pcm_sframes_t snd_pcm_hw_writei(")
assert "snd_pcm_mmap_appl_forward" in extract(hw, "static snd_pcm_sframes_t snd_pcm_hw_mmap_commit(")
assert "doesn't update the application pointer" in pcm.read_text()
main = r"""
static int ack(struct snd_pcm_substream *s) {
    struct snd_soc_component c={0};return q6asm_dai_ack(&c,s);
}
int main(void) {
    struct q6asm_dai_rtd prtd={.state=Q6ASM_STREAM_RUNNING};
    struct snd_pcm_mmap_control control={0};
    struct snd_pcm_runtime rt={.private_data=&prtd,.control=&control,
        .period_size=960,.buffer_size=2880,.boundary=288000};
    struct snd_pcm_ops ops={.ack=ack};
    struct snd_pcm_substream sub={.runtime=&rt,.ops=&ops,.stream=SNDRV_PCM_STREAM_PLAYBACK};
    snd_pcm_t slave={0};
    snd_pcm_direct_t d={.appl_ptr=960,.slave_period_size=960,.slave_buffer_size=2880,
        .slave_boundary=288000,.spcm=&slave};
    snd_pcm_t local={.private_data=&d,.boundary=288000,.buffer_size=2880};
    snd_pcm_dmix_sync_area(&local);
    assert(mixed==960 && d.slave_appl_ptr==960 && control.appl_ptr==0);
    assert(ack(&sub)==0 && queued==0);
    puts("PASS actual dmix transfers local frames without kernel appl_ptr; actual Q6ASM queues zero DSP periods");
    assert(pcm_lib_apply_appl_ptr(&sub,960)==0 && control.appl_ptr==960 && queued==1);
    assert(pcm_lib_apply_appl_ptr(&sub,1920)==0 && control.appl_ptr==1920 && queued==2);
    puts("PASS actual direct kernel pointer movement invokes Q6ASM ack and queues one DSP period per 960 frames");
    assert(!duo_shared_transport_supported());
    struct duo_route r={.card=3,.output=DUO_SPEAKER,.eq=1};
    char c[768],m[192];assert(!duo_format_route(&r,c,sizeof c,m,sizeof m));
    assert(strstr(c,"hw:3,0") && strstr(c,"banana_eq") && !strstr(c,"dmix") && !strcmp(m,"3 PCM\n"));
    r.output=DUO_HEADPHONES;
    assert(!duo_format_route(&r,c,sizeof c,m,sizeof m));
    assert(strstr(c,"hw:3,1") && !strstr(c,"dmix") && !strcmp(m,"3 HP\n"));
    puts("PASS production gate retired; ordinary direct speaker EQ/HP route retained");
}
"""
with tempfile.TemporaryDirectory(prefix="banana-q6asm-source-") as td:
    src = Path(td) / "test.c"
    obj = Path(td) / "test"
    src.write_text(defs + "\n".join(funcs) + main)
    subprocess.run([os.environ.get("CC","cc"),"-std=gnu11","-O2","-Wall","-Wextra","-Werror",
                    "-Wno-unused-parameter","-Wno-unused-function","-Wno-sign-compare",
                    "-I"+str(repo/"system/bananad"),str(src),"-o",str(obj)], check=True)
    subprocess.run([str(obj)], check=True)

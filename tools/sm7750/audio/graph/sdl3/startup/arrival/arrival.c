// SPDX-License-Identifier: MIT
// Test-only ALSA filter. Observe the first active transfer after silence.
#include <alsa/asoundlib.h>
#include <alsa/pcm_external.h>
#include <stdint.h>
#include <time.h>

struct meter { snd_pcm_extplug_t plug; unsigned quiet; };

static snd_pcm_sframes_t transfer(snd_pcm_extplug_t *p,
    const snd_pcm_channel_area_t *dst, snd_pcm_uframes_t to,
    const snd_pcm_channel_area_t *src, snd_pcm_uframes_t from,
    snd_pcm_uframes_t frames)
{
    struct meter *m = p->private_data;
    if (p->channels != 2 || p->rate != 48000 || p->slave_format != p->format ||
        (p->format != SND_PCM_FORMAT_S16_LE && p->format != SND_PCM_FORMAT_S32_LE))
        return -EINVAL;
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts)) return -errno;
    const int wide = p->format == SND_PCM_FORMAT_S32_LE;
    for (snd_pcm_uframes_t i=0; i<frames; ++i) {
        int active=0;
        for (int c=0; c<2; ++c) {
            if ((src[c].first | src[c].step) & 7) return -EINVAL;
            const char *s=(const char *)src[c].addr+src[c].first/8+(i+from)*(src[c].step/8);
            int16_t v;
            memcpy(&v,s+(wide?2:0),sizeof v);
            if (v>200 || v< -200) active=1;
        }
        if (!active) {
            if (m->quiet<4800) ++m->quiet;
        } else {
            if (m->quiet>=4800)
                fprintf(stderr,"arrival_us=%lld frame=%lu count=%lu bits=%d\n",
                    (long long)ts.tv_sec*1000000+ts.tv_nsec/1000,i,frames,wide?32:16);
            m->quiet=0;
        }
    }
    int rc=snd_pcm_areas_copy(dst,to,src,from,2,frames,p->format);
    return rc<0?rc:(snd_pcm_sframes_t)frames;
}
static int finish(snd_pcm_extplug_t *p){free(p->private_data);return 0;}
static const snd_pcm_extplug_callback_t callbacks={.transfer=transfer,.close=finish};

SND_PCM_PLUGIN_DEFINE_FUNC(arrival)
{
    snd_config_t *slave;
    if (stream!=SND_PCM_STREAM_PLAYBACK || snd_config_search(conf,"slave",&slave)<0)
        return -EINVAL;
    struct meter *m=calloc(1,sizeof *m);
    if (!m) return -ENOMEM;
    m->quiet=4800;
    m->plug=(snd_pcm_extplug_t){.version=SND_PCM_EXTPLUG_VERSION,
        .name="Test PCM arrival",.callback=&callbacks,.private_data=m};
    int rc=snd_pcm_extplug_create(&m->plug,name,root,slave,stream,mode);
    if(rc<0){free(m);return rc;}
    *pcmp=m->plug.pcm;
    return 0;
}
SND_PCM_PLUGIN_SYMBOL(arrival);

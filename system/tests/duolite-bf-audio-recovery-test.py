#!/usr/bin/env python3
"""Fault-inject the actual patched BananaFront audio.c; no PCM device."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

src = Path(sys.argv[1]).resolve(strict=True)
c = (src / 'src/audio.c').read_text()
body = c[c.index('static snd_pcm_t* g_pcm;'):]
stub = r'''
#define _GNU_SOURCE
#include <assert.h>
#include <errno.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "audio.h"
#include "duo_menu_cues.h"
typedef int snd_pcm_hw_params_t, snd_pcm_sw_params_t;
typedef unsigned long snd_pcm_uframes_t;
typedef long snd_pcm_sframes_t;
typedef struct { int valid; } snd_pcm_t;
typedef struct { int unused; } bf_resampler;
static snd_pcm_t mock={1};
static int mock_hw, mock_sw, open_fault, setup_fault, closes, drops, free_hw, prepares, resumes, recovers;
static int prepare_rc, resume_rc, close_rc, open_delay, silent_writes;
static int refreshes,refresh_rc,open_calls;
static int snd_config_update_free_global(void){refreshes++;return refresh_rc;}
static long avail_seq[3], write_seq[3];
static unsigned avpos,wpos, writes;
static atomic_uint tick;
enum { SND_PCM_STREAM_PLAYBACK,SND_PCM_NONBLOCK,SND_PCM_ACCESS_RW_INTERLEAVED,SND_PCM_FORMAT_S16_LE };
#define snd_pcm_hw_params_alloca(p) (*(p)=&mock_hw)
#define snd_pcm_sw_params_alloca(p) (*(p)=&mock_sw)
static void bf_resampler_reset(bf_resampler *r) { r->unused=0; }
static size_t bf_resample(bf_resampler*r,const int16_t*d,size_t n,int16_t*out,size_t max,double ratio) {
    assert(n<=max);memcpy(out,d,n*4);return n;
}
static double bf_now_ms(void){return atomic_fetch_add(&tick,1);}
#define bf_log(...) ((void)0)
static double bf_drc_ratio(double base,double fill,double d){return base;}
static const char *snd_strerror(int e){return "fixture";}
static int snd_pcm_open(snd_pcm_t **p,const char*d,int stream,int flags){
    ++open_calls;
    if(open_delay){struct timespec t={.tv_nsec=20000000};nanosleep(&t,NULL);}
    if(open_fault)return open_fault;
    *p=&mock;return 0;
}
#define snd_pcm_hw_params_any(...) (setup_fault==1?-EINVAL:0)
#define snd_pcm_hw_params_set_access(...) 0
#define snd_pcm_hw_params_set_format(...) 0
#define snd_pcm_hw_params_set_channels(...) 0
#define snd_pcm_hw_params_set_rate_near(...) 0
#define snd_pcm_hw_params_set_buffer_time_near(...) 0
#define snd_pcm_hw_params_set_period_time_near(...) 0
#define snd_pcm_hw_params(...) 0
static int snd_pcm_hw_params_get_buffer_size(snd_pcm_hw_params_t*p,snd_pcm_uframes_t*n){*n=8;return setup_fault==2?-EINVAL:0;}
static int snd_pcm_hw_params_get_period_size(snd_pcm_hw_params_t*p,snd_pcm_uframes_t*n,void*d){*n=2;return 0;}
#define snd_pcm_sw_params_current(...) 0
#define snd_pcm_sw_params_set_start_threshold(...) 0
#define snd_pcm_sw_params(...) (setup_fault==3?-EINVAL:0)
static int snd_pcm_drop(snd_pcm_t*p){assert(p==&mock);drops++;return 0;}
static int snd_pcm_hw_free(snd_pcm_t*p){assert(p==&mock);free_hw++;return -EIO;}
static int snd_pcm_close(snd_pcm_t*p){assert(p==&mock);closes++;return close_rc;}
static int snd_pcm_prepare(snd_pcm_t*p){assert(p==&mock);prepares++;return prepare_rc;}
static int snd_pcm_resume(snd_pcm_t*p){assert(p==&mock);resumes++;return resume_rc;}
static int snd_pcm_recover(snd_pcm_t*p,int e,int quiet){recovers++;return snd_pcm_prepare(p);}
static snd_pcm_sframes_t snd_pcm_avail(snd_pcm_t*p){assert(p==&mock&&avpos<3);return avail_seq[avpos++];}
static snd_pcm_sframes_t snd_pcm_writei(snd_pcm_t*p,const int16_t*d,snd_pcm_uframes_t n){
    assert(p==&mock&&wpos<3);
    bool zero=true;for(size_t i=0;i<n*2;i++)if(d[i])zero=false;
    silent_writes+=zero;writes++;return write_seq[wpos++];
}
static int snd_pcm_delay(snd_pcm_t*p,snd_pcm_sframes_t*d){*d=0;return 0;}
static int snd_pcm_wait(snd_pcm_t*p,int ms){return 0;}
'''
tail = r'''
static void reset(size_t n)
{
    __atomic_store_n(&g_pcm,&mock,__ATOMIC_RELEASE);
    buf_frames=8;period_frames=2;
    free(acc);acc=calloc(n+1,4);assert(acc);
    acc_cap=n+1;acc_n=n;for(size_t i=0;i<n;i++)acc[2*i]=acc[2*i+1]=(int16_t)(i+1);
    memset(&st,0,sizeof st);
    prepares=resumes=recovers=writes=silent_writes=avpos=wpos=0;
    prepare_rc=resume_rc=0;
    for(unsigned i=0;i<3;i++){avail_seq[i]=8;write_seq[i]=n;}
}
int main(void)
{
    setenv("BANANAFRONT_DUOLITE_PORTRAIT","1",1);
    reset(6);avail_seq[0]=-EPIPE;
    bf_audio_flush();assert(prepares==1&&recovers==0&&silent_writes==0&&writes==1&&st.underruns==1&&acc_n==0);
    reset(8);avail_seq[0]=-ESTRPIPE;resume_rc=-EAGAIN;
    bf_audio_flush();assert(resumes==1&&prepares==0&&recovers==0&&writes==0&&acc_n==4&&acc[0]==5&&st.dropped==4);
    reset(6);avail_seq[0]=-ESTRPIPE;
    bf_audio_flush();assert(resumes==1&&prepares==0&&recovers==0&&writes==1&&silent_writes==0);
    reset(6);avail_seq[0]=-ESTRPIPE;resume_rc=-ENOSYS;
    bf_audio_flush();assert(resumes==1&&prepares==1&&recovers==0&&writes==1);
    reset(7);avail_seq[0]=-EPIPE;prepare_rc=-EIO;
    bf_audio_flush();assert(prepares==1&&writes==0&&acc_n==4&&acc[0]==4&&st.dropped==3);
    reset(6);write_seq[0]=-EPIPE;write_seq[1]=6;
    bf_audio_flush();assert(prepares==1&&writes==2&&silent_writes==0&&acc_n==0);
    reset(6);avail_seq[0]=-EPIPE;write_seq[0]=-EPIPE;
    bf_audio_flush();assert(prepares==1&&writes==1&&acc_n==4&&acc[0]==3);
    reset(8);write_seq[0]=2;
    bf_audio_flush();assert(prepares==0&&writes==1&&st.written==2&&st.dropped==2&&acc_n==4&&acc[0]==5);
    reset(8);avail_seq[0]=-EAGAIN;
    bf_audio_flush();assert(prepares==0&&resumes==0&&writes==0&&acc_n==4);
    reset(8);write_seq[0]=-EINTR;
    bf_audio_flush();assert(prepares==0&&resumes==0&&writes==1&&acc_n==4);
    // Stock other-model policy is retained exactly, including its historical
    // recover + prepare + half-buffer silence path.
    unsetenv("BANANAFRONT_DUOLITE_PORTRAIT");reset(3);avail_seq[0]=-EPIPE;write_seq[0]=4;write_seq[1]=3;
    bf_audio_flush();assert(recovers==1&&prepares==2&&silent_writes==1&&writes==2);
    setenv("BANANAFRONT_DUOLITE_PORTRAIT","1",1);
    // A real opening pthread must finish and be closed before release/reinit;
    // even failing hw_free or close cannot skip ownership release.
    bf_audio_close();int base=closes;close_rc=-EIO;open_delay=1;
    assert(bf_audio_open("fixture",60));bf_audio_close();
    assert(closes==base+1&&free_hw>=2&&!pcm&&!duo_open_joinable);
    open_delay=0;setenv("BANANAFRONT_AUDIO_SYNC_OPEN","1",1);
    for(setup_fault=1;setup_fault<=3;setup_fault++){
        base=closes;assert(!bf_audio_open("fixture",60));assert(!pcm&&closes==base+1);
    }
    setup_fault=0;int refresh_before=refreshes;
    assert(bf_audio_open("fixture",60));assert(pcm==&mock&&refreshes==refresh_before+1);
    assert(!bf_audio_open("fixture",60));assert(refreshes==refresh_before+1);
    bf_audio_close();assert(!pcm);
    // After ownership release, a new Lite open cannot use previous
    // ALSA routing. On config-refresh error do not open any PCM at all.
    refresh_before=refreshes;int open_before=open_calls;refresh_rc=-EIO;
    assert(!bf_audio_open("fixture",60));assert(!pcm&&refreshes==refresh_before+1&&open_calls==open_before);
    refresh_rc=0;assert(bf_audio_open("fixture",60));assert(refreshes==refresh_before+2&&open_calls==open_before+1);bf_audio_close();
    unsetenv("BANANAFRONT_DUOLITE_PORTRAIT");refresh_before=refreshes;
    assert(bf_audio_open("fixture",60));assert(refreshes==refresh_before);bf_audio_close();
    puts("PASS Lite audio: bounded XRUN/suspend, no added silence, latest backlog, partials, ownership join, setup failure, fresh route/refusal, stock path");
}
'''
with tempfile.TemporaryDirectory(prefix='duolite-bf-audio-') as td:
    p=Path(td);test=p/'test.c';exe=p/'test';test.write_text(stub+body+tail)
    subprocess.run(['cc','-std=gnu11','-O1','-g','-fno-omit-frame-pointer',
                    '-fsanitize=address,undefined','-Werror=incompatible-pointer-types','-pthread','-I'+str(src/'src'),
                    str(test),'-o',str(exe)],check=True)
    subprocess.run([str(exe)],env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0:halt_on_error=1'},check=True,timeout=10)

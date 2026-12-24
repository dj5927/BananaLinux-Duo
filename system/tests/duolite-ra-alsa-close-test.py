#!/usr/bin/env python3
"""Exact RA PCM destructor fixture; ALSA close frees the handle even on error."""
from pathlib import Path
import argparse,os,subprocess,tempfile
p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("--expect-uaf",action="store_true");a=p.parse_args()
s=a.source.read_text();i=s.index("void alsa_free_pcm(snd_pcm_t *pcm)");j=s.index("\n}",i)+2
prolog=r'''
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
typedef int64_t retro_time_t;
typedef struct {int stream;char name[16];} snd_pcm_t;
static int drops,closes,drop_result,close_result;
static int snd_pcm_drop(snd_pcm_t *p){assert(p);drops++;return drop_result;}
/* Pinned ALSA 1.2.15.3 snd_pcm_close calls snd_pcm_free even if the
   backend close/hw_free failed. This mock has exactly that lifetime. */
static int snd_pcm_close(snd_pcm_t *p){assert(p);closes++;free(p);return close_result;}
static __attribute__((noinline)) int snd_pcm_stream(snd_pcm_t*p){return p->stream;}
static __attribute__((noinline)) const char* snd_pcm_name(snd_pcm_t*p){return p->name;}
static const char* snd_pcm_stream_name(int s){return s?"capture":"playback";}
static const char* snd_strerror(int r){(void)r;return "injected error";}
static retro_time_t cpu_features_get_time_usec(void){static retro_time_t n;return n+=1000;}
static bool string_is_equal(const char*a,const char*b){return !strcmp(a,b);}
#define RARCH_WARN(...) fprintf(stderr,__VA_ARGS__)
#define RARCH_LOG(...) fprintf(stderr,__VA_ARGS__)
'''
tail=r'''
static void check(int d,int c) {
    snd_pcm_t*p=calloc(1,sizeof *p);assert(p);
    strcpy(p->name,"fixture");drop_result=d;close_result=c;
    alsa_free_pcm(p);
}
int main(void) {
    check(0,-5);check(-5,-5);check(0,0);alsa_free_pcm(NULL);
    assert(drops==3&&closes==3);
    puts("PASS current exact RA PCM close: error path never dereferences freed handle");
}
'''
with tempfile.TemporaryDirectory(prefix="ra-pcm-close-") as td:
    d=Path(td);src=d/"test.c";src.write_text(prolog+s[i:j]+tail);exe=d/"test"
    subprocess.run(["cc","-std=c11","-O1","-g","-fno-omit-frame-pointer","-fsanitize=address,undefined",
                    str(src),"-o",str(exe)],check=True)
    r=subprocess.run([exe],env={**os.environ,"BANANA_TOP_ROTATION":"270","ASAN_OPTIONS":"detect_leaks=0:halt_on_error=1"},
                     capture_output=True,text=True,timeout=10)
    if a.expect_uaf:
        assert r.returncode!=0 and "heap-use-after-free" in r.stderr,(r.returncode,r.stderr)
        print("REPRODUCED Alpha6 exact alsa_free_pcm() heap-use-after-free after error-returning close")
    else:
        assert r.returncode==0,(r.returncode,r.stderr)
        assert "PASS current exact RA PCM close" in r.stdout
        print(r.stdout.strip())

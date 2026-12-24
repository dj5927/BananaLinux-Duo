#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compile exact applied producer functions with deterministic DRM event/clock fixtures."""
import pathlib,re,sys,tempfile,subprocess
src=pathlib.Path(sys.argv[1]).resolve()
text=(src/"kms.c").read_text()
def fn(n):
    match=re.search(r"(?m)^(?:static )?\w+ "+n+r"\([^;]*?\)\s*\{",text)
    if not match: raise ValueError(n)
    i=match.end();depth=1
    while depth:
        depth+=(text[i]=="{")-(text[i]=="}");i+=1
    return text[match.start():i]
header=r'''
#include "fbneo-dual-transport.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#define RETRO_PIXEL_FORMAT_XRGB8888 1
#define BF_DUO_EFFECT_OFF 0
typedef struct{uint32_t w,h,pitch;void*map;size_t size;int lx,ly,lw,lh;}buf_t;
static struct{bool arcade_fit,hw,shader;int duo_effect,core_fmt,cpu_pitch;
 unsigned src_w,src_h,crtc;float aspect;uint8_t*cpu_src;
 int pending,shown,out_pending,out_shown;double last_flip;}K;
static struct {unsigned events,crtc;}D;
'''
state=text[text.index("static struct {\n    struct fbneo_dual_transport *t;"):text.index("static bool fbneo_number")]
mock=r'''
static double now;
static double bf_now_ms(void){return now;}
#define bf_log(...) ((void)0)
'''
test=r'''
int main(void){
 struct fbneo_dual_transport *t=malloc(sizeof *t);assert(t&&fbneo_dual_init(t,23));
 FB.t=t;FB.generation=23;
 fbneo_dual_set_paused(t,false);uint32_t epoch=fbneo_dual_epoch(t,23);assert(epoch);
 uint32_t raw[8*16];for(unsigned i=0;i<128;i++)raw[i]=0xff000000|i;
 K.arcade_fit=true;K.aspect=.5;K.src_w=8;K.src_h=16;K.cpu_pitch=32;
 K.core_fmt=RETRO_PIXEL_FORMAT_XRGB8888;K.cpu_src=(uint8_t*)raw;K.crtc=19;
 K.pending=-1;K.shown=0;K.out_pending=-1;K.out_shown=-1;
 buf_t b={1080,1920,1080*4,NULL,1080*1920*4,0,0,0,0};
 b.map=malloc(b.size);assert(b.map);
 assert(fbneo_split_draw(&b,false)==1&&FB.pending);
 assert(fbneo_dual_load(&t->top_seq)==0);
 K.pending=1;on_flip(3,10,0,0,20,NULL);
 assert(FB.pending&&fbneo_dual_load(&t->top_seq)==0&&K.pending==1);
 on_flip(3,11,0,0,19,NULL);
 assert(!FB.pending&&FB.shown_split&&fbneo_dual_load(&t->top_seq)==1);
 struct duo_fbneo_frame frame;
 struct fbneo_dual_slot *slot=fbneo_dual_take(t,23,0,epoch,&frame);assert(slot);
 fbneo_dual_release(slot);assert(fbneo_dual_displayed(t,23,1,epoch));
 assert(fbneo_split_draw(&b,false)==1);
 K.pending=2;on_flip(3,12,0,0,19,NULL);assert(fbneo_dual_load(&t->top_seq)==2);
 now=1;assert(fbneo_split_draw(&b,false)==-1);
 now=52;assert(fbneo_split_draw(&b,true)==0&&FB.failed&&fbneo_dual_load(&t->producer_failed));
 free(t);free(b.map);puts("PASS: producer reserve, unrelated CRTC ignored, exact flip enables read, ack required, duplicate timeout fail");
}
'''
body=header+state+mock+"\n".join(fn(n) for n in ("fbneo_split_fail","bf_video_fbneo_pause","fbneo_abort_pending","fbneo_split_draw","on_flip"))+test
with tempfile.TemporaryDirectory() as tmp:
    p=pathlib.Path(tmp);(p/"fixture.c").write_text(body)
    subprocess.run(["cc","-O2","-Wall","-Wextra","-Wno-unused-parameter","-fsanitize=undefined","-I",str(src),str(p/"fixture.c"),"-o",str(p/"test")],check=True)
    subprocess.run([str(p/"test")],check=True)

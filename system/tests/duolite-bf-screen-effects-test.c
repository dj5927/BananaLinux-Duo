/* SPDX-License-Identifier: MIT */
#include "duo_portrait.h"
#include <assert.h>
#include <stdio.h>
#include <time.h>
#include <stdlib.h>

static uint32_t pix(uint32_t *p,int x,int y) { return p[y*10+x]; }
int main(void)
{
    uint32_t input[4]={0xffffffff,0xff808080,0xffff0000,0xff00ff00}, out[120]={0};
    assert(bf_duo_effect_name("zfast-lcd")==BF_DUO_EFFECT_LCD);
    assert(bf_duo_effect_name("sharp-bilinear")==BF_DUO_EFFECT_OFF);
    for(int e=0;e<3;e++) {
        assert(bf_duo_blit270_effect((void*)out,40,10,12,(void*)input,8,2,2,4,0,0,8,8,e));
        assert(pix(out,0,11)==0xffffffff);
        assert(pix(out,3,11)==(e ? 0xff7f7f7f : 0xffffffff));
        assert(pix(out,0,8)==(e==1 ? 0xff7f7f7f : 0xffffffff));
        assert(pix(out,4,11)==0xffff0000);
        assert(!pix(out,9,11));
    }
    assert(bf_duo_blit270((void*)out,40,10,12,(void*)input,8,2,2,4,0,0,8,8));
    assert(pix(out,3,11)==0xffffffff && pix(out,0,8)==0xffffffff);
    uint16_t rgb565=0xffff;
    assert(bf_duo_blit270_effect((void*)out,40,10,12,(void*)&rgb565,2,1,1,2,0,0,8,8,BF_DUO_EFFECT_LCD));
    assert(pix(out,3,11)==0xff7f7f7f);
    assert(!bf_duo_blit270_effect((void*)out,39,10,12,(void*)input,8,2,2,4,0,0,8,8,1));
    uint32_t *frame=malloc(1080*1920*4), *src=malloc(640*480*4);
    assert(frame&&src);
    memset(src,0x7f,640*480*4);
    for(int e=0;e<3;e++) {
        clock_t t=clock();
        for(int i=0;i<60;i++) assert(bf_duo_blit270_effect((void*)frame,4320,1080,1920,(void*)src,2560,640,480,4,240,0,1440,1080,e));
        printf("effect=%d CPU benchmark ms/frame %.3f (synthetic only)\n",e,1000.0*(clock()-t)/CLOCKS_PER_SEC/60);
    }
    free(frame);free(src);puts("PASS orientation, grid, CRT, off, RGB565, guards");
}

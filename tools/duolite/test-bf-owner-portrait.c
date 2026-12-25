/* Actual upstream-vs-patched portrait blit benchmark, no DRM or device. */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <time.h>
#include <string.h>
#include <assert.h>
#include <math.h>
#define bf_duo_rgb565 old_rgb565
#define bf_duo_effect old_effect
#define BF_DUO_EFFECT_OFF OLD_OFF
#define BF_DUO_EFFECT_LCD OLD_LCD
#define BF_DUO_EFFECT_CRT OLD_CRT
#define bf_duo_effect_name old_effect_name
#define bf_duo_dark old_dark
#define bf_duo_blit270_effect old_blit
#define bf_duo_blit270 old_plain
#include "baseline/duo_portrait.h"
#undef bf_duo_rgb565
#undef bf_duo_effect
#undef BF_DUO_EFFECT_OFF
#undef BF_DUO_EFFECT_LCD
#undef BF_DUO_EFFECT_CRT
#undef bf_duo_effect_name
#undef bf_duo_dark
#undef bf_duo_blit270_effect
#undef bf_duo_blit270
#undef BF_DUO_PORTRAIT_H
#include "candidate/duo_portrait.h"
static double ms(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC_RAW,&t);return t.tv_sec*1000.0+t.tv_nsec/1e6;}
static uint32_t rng=0x8f7a9b21;
static uint8_t randbyte(void){rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;return (uint8_t)rng;}
int main(void){
 const int pw=1080,ph=1920;size_t dp=pw*4+64,n=dp*ph;
 uint8_t *a=malloc(n),*b=malloc(n);
 assert(a&&b);
 const struct {int sw,sh,lx,ly,lw,lh;} modes[]={
  {240,160,150,0,1620,1080},{320,224,188,0,1544,1080},
  {256,224,344,0,1232,1080},{640,480,240,0,1440,1080},
  {320,240,0,0,1920,1080},{17,11,11,13,1879,1043},
  {1920,1080,400,100,1120,880}
 };
 int tests=0;
 for(size_t m=0;m<sizeof modes/sizeof *modes;m++){
  const int sw=modes[m].sw,sh=modes[m].sh,lx=modes[m].lx,ly=modes[m].ly,lw=modes[m].lw,lh=modes[m].lh;
  // The actual embedded GPU shader uses highp float and explicit floor
  // of the native sample centre. Verify its coordinate formula at every
  // row/column against the CPU integer formula, including irregular geometry.
  for(int px=0;px<lh;px++)assert((int)floorf((px+0.5f)*sh/lh)==(int)((uint64_t)(2*px+1)*sh/(2*lh)));
  for(int py=0;py<lw;py++)assert((int)floorf((lw-py-0.5f)*sw/lw)==(int)((uint64_t)(2*(lw-1-py)+1)*sw/(2*lw)));
  for(int bytes=2;bytes<=4;bytes+=2){
   const size_t sp=sw*bytes+16,sz=sp*sh;uint8_t *s=malloc(sz);assert(s);
   for(size_t i=0;i<sz;i++)s[i]=randbyte();
   for(int effect=0;effect<3;effect++){
    memset(a,0xab,n);memset(b,0xab,n);
    assert(old_blit(a,dp,pw,ph,s,sp,sw,sh,bytes,lx,ly,lw,lh,(enum old_effect)effect));
    assert(bf_duo_blit270_effect(b,dp,pw,ph,s,sp,sw,sh,bytes,lx,ly,lw,lh,(enum bf_duo_effect)effect));
    assert(!memcmp(a,b,n));tests++;
    if(m<5 && effect==0){
     double old=0,new=0;
     for(int i=0;i<100;i++){
      double t=ms(); old_blit(a,dp,pw,ph,s,sp,sw,sh,bytes,lx,ly,lw,lh,OLD_OFF);old+=ms()-t;
      t=ms();bf_duo_blit270(b,dp,pw,ph,s,sp,sw,sh,bytes,lx,ly,lw,lh);new+=ms()-t;
     }
     printf("%dx%d %dbpp baseline %.3fms optimized %.3fms ratio %.2fx\n",sw,sh,bytes*8,old/100,new/100,old/new);
    }
   }
   free(s);
  }
 }
 // GLES RGB565 normalized sampling is reconstructed into the same bit
 // replicated RGB888 values as the CPU. Exhaust the channel combinations.
 for(unsigned p=0;p<65536;p++){
  unsigned r=p>>11,g=(p>>5)&63,bb=p&31;
  float rr=floorf((r/31.0f)*31.0f+0.5f),gg=floorf((g/63.0f)*63.0f+0.5f),rb=floorf((bb/31.0f)*31.0f+0.5f);
  uint32_t rgb=0xff000000u|((uint32_t)(rr*8+floorf(rr/4))<<16)|((uint32_t)(gg*4+floorf(gg/16))<<8)|(uint32_t)(rb*8+floorf(rb/4));
  assert(rgb==old_rgb565((uint16_t)p));
 }
 printf("PASS GPU nearest-coordinate formula and all 65536 RGB565 channel reconstructions (host arithmetic)\n");
 printf("PASS %d exact full-buffer comparisons, including padding/letterbox/all effects and downscale\n",tests);
 free(a);free(b);return 0;
}

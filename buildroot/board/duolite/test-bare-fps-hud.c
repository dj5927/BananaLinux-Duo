/* SPDX-License-Identifier: MIT */
#include "../../duolite-game-hud.h"
#include <assert.h>
#include <stdlib.h>
struct canvas { int w,h; uint32_t *p; };
static void rect(void *arg,int x,int y,int w,int h,uint32_t c)
{
 struct canvas *a=arg;assert(x>=0&&y>=0&&w>0&&h>0&&x+w<=a->w&&y+h<=a->h);
 for(int j=y;j<y+h;j++) for(int i=x;i<x+w;i++) a->p[j*a->w+i]=c|0xff000000u;
}
static unsigned digest(struct canvas *a)
{
 unsigned v=0,white=0,black=0,unchanged=0;
 for(int i=0;i<a->w*a->h;i++){
 uint32_t p=a->p[i];v=v*16777619u^p;
 if(p==0xffffffffu)white++;else if(p==0xff000000u)black++;else {assert(p==0xff556677u);unchanged++;}
 }
 assert(white&&black&&unchanged>(unsigned)(a->w*a->h/2));return v;
}
static void reset(struct canvas *a){for(int i=0;i<a->w*a->h;i++)a->p[i]=0xff556677u;}
int main(void)
{
 assert(banana_hud_fps_value(-1,600)==-1);
 assert(banana_hud_fps_value(599,-1)==599);
 assert(banana_hud_fps_value(600,300)==300);
 assert(banana_hud_fps_value(600,590)==600);
 assert(banana_hud_fps_value(2508,-1)==2508);
 assert(banana_hud_fps_value(6229,-1)==6229);
 int widths[]={640,1280,1920};
 for(unsigned i=0;i<3;i++){
  struct canvas c={widths[i],100,calloc((size_t)widths[i]*100,4)};assert(c.p);
  reset(&c);banana_hud_fps(rect,&c,c.w,-1);
  for(int j=0;j<c.w*c.h;j++)assert(c.p[j]==0xff556677u);
  banana_hud_fps(rect,&c,c.w,599);unsigned normal=digest(&c);
  reset(&c);banana_hud_fps(rect,&c,c.w,2508);unsigned turbo=digest(&c);
  reset(&c);banana_hud_fps(rect,&c,c.w,6229);unsigned max=digest(&c);
  assert(normal!=turbo&&turbo!=max&&normal!=max);
  /* no rectangle behind blank digit advance (black outlines only). */
  assert(c.p[(c.w/320)*6*c.w+(c.w/320)*3]==0xff556677u);
  free(c.p);
 }
 puts("PASS true primary value; hidden, white digits, black outline, no box, turbo distinct");
}

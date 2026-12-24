// SPDX-License-Identifier: GPL-3.0-or-later
#include "duo-layout.h"
#include "duo-layout-reference.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
int main(void) {
  const int sw=1296,sh=1920;
  uint32_t *src=malloc((size_t)sw*sh*4),*old=malloc((size_t)1928*1928*4),*now=malloc((size_t)1928*1928*4);
  assert(src&&old&&now);
  for(int y=0;y<sh;y++) for(int x=0;x<sw;x++) src[y*sw+x]=(uint32_t)(0xf1100000u^(y*0x100981u+x*731u));
  unsigned cases=0;
  for(int rotated=0;rotated<=1;rotated++)for(int rgba=0;rgba<=1;rgba++)
  for(int mode=0;mode<5;mode++)for(int padded=0;padded<=1;padded++) {
    int w=rotated?1920:1280,h=rotated?1080:960,cols=rotated?h:w,rows=rotated?w:h,pitch=cols+padded*8;
    struct duo_rect f=mode==0?(struct duo_rect){0,960,1280,960}:(struct duo_rect){7,20+mode,399+mode,241+mode};
    struct duo_rect t=duo_fit(w,h,f.w,f.h,mode==1,mode==2?1:mode==3?2:0);
    if(mode==4) t=(struct duo_rect){13,17,w-26,h-34};
    struct reference_rect rf={f.x,f.y,f.w,f.h},rt={t.x,t.y,t.w,t.h};
    for(int i=0;i<pitch*rows;i++) old[i]=now[i]=0xdeadbeef;
    reference_copy(old,pitch,w,h,rotated,src,sw,rf,rt,rgba,0xaabbccddu);
    duo_copy(now,pitch,w,h,rotated,src,sw,f,t,rgba,0xaabbccddu);
    assert(!memcmp(old,now,(size_t)pitch*rows*4));
    // Negative stride is the classic bottom-up source; retain complete
    // comparison through the unmodified generic fallback.
    if(mode==0) {
      reference_copy(old,pitch,w,h,rotated,src+(size_t)(sh-1)*sw,-sw,rf,rt,rgba,0x11223344u);
      duo_copy(now,pitch,w,h,rotated,src+(size_t)(sh-1)*sw,-sw,f,t,rgba,0x11223344u);
      assert(!memcmp(old,now,(size_t)pitch*rows*4));cases++;
    }
    cases++;
  }
  printf("PASS %u full-panel pixel equivalence cases, pitch padding, rotation, scaling, crop, RGBA/XRGB, negative stride\n",cases);
  clock_t t=clock();for(int i=0;i<40;i++)reference_copy(old,1280,1280,960,0,src,sw,(struct reference_rect){0,960,1280,960},(struct reference_rect){0,0,1280,960},0,0);
  double original=(double)(clock()-t)/CLOCKS_PER_SEC;
  t=clock();for(int i=0;i<40;i++)duo_copy(now,1280,1280,960,0,src,sw,(struct duo_rect){0,960,1280,960},(struct duo_rect){0,0,1280,960},0,0);
  double improved=(double)(clock()-t)/CLOCKS_PER_SEC;
  assert(!memcmp(old,now,1280u*960u*4));printf("Host lower copy: %.3f -> %.3f s (40 frames; not device timing)\n",original,improved);
  free(src);free(old);free(now);
}

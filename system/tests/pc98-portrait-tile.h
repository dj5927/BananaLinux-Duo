/* SPDX-License-Identifier: Zlib */
#ifndef BANANA_PORTRAIT_TILE_H
#define BANANA_PORTRAIT_TILE_H
#include <stdint.h>
#include <stddef.h>
#include <string.h>
/* Exact nearest-neighbour 270-degree scanout. Stage eight rows in cached
 * memory, then stream contiguous spans to the dumb scanout mapping. */
static inline int banana_portrait_tile(void *out, int op, int pw, int ph,
    const void *in, int ip, int w, int h, int gl, int bgra)
{
    enum { MAX=4096, B=8 };
    int xm[MAX], ym[MAX], fw=ph, fh, left, top, x, y, j, rows;
    uint32_t band[B][MAX];
    if (!out || !in || pw<1 || ph<1 || pw>MAX || ph>MAX ||
        w<1 || h<1 || w>MAX || h>MAX || op<pw*4 || ip<w*4) return 0;
    fh=(int)((int64_t)ph*h/w);
    if(fh>pw){fh=pw;fw=(int)((int64_t)pw*w/h);}
    if(fw<1)fw=1;
    if(fh<1)fh=1;
    left=(ph-fw)/2;top=(pw-fh)/2;
    for(x=0;x<pw;x++) {
        int ry=x-top;
        xm[x]=ry>=0&&ry<fh?(int)((int64_t)ry*h/fh):-1;
        if(gl&&xm[x]>=0)xm[x]=h-1-xm[x];
    }
    for(y=0;y<ph;y++) {
        int rx=ph-1-y-left;
        ym[y]=rx>=0&&rx<fw?(int)((int64_t)rx*w/fw):-1;
    }
    for(y=0;y<ph;y+=B){
        rows=ph-y<B?ph-y:B;
        for(x=0;x<pw;x++){
            const unsigned char *src=xm[x]<0?NULL:(const unsigned char*)in+(size_t)xm[x]*ip;
            uint32_t prev=0;int prevcol=-2;
            for(j=0;j<rows;j++){
                int col=ym[y+j];
                if(col!=prevcol){
                    prev=0;
                    if(src&&col>=0){
                        memcpy(&prev,src+(size_t)col*4,4);
                        if(gl&&!bgra)prev=(prev&0xff00ff00u)|((prev&255u)<<16)|((prev>>16)&255u);
                    }
                    prevcol=col;
                }
                band[j][x]=prev;
            }
        }
        for(j=0;j<rows;j++)memcpy((unsigned char*)out+(size_t)(y+j)*op,band[j],(size_t)pw*4);
    }
    return 1;
}
#endif

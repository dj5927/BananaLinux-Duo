#include "duolite-neon.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(void)
{
    enum { W=1920, H=1080 };
    for (int pad=0; pad<=1; ++pad) {
        int ip=4*W+pad*36, op=4*H+pad*32;
        size_t n=(size_t)ip*H, m=(size_t)op*W;
        uint8_t *src=malloc(n), *dst=malloc(m), *ref=malloc(m);
        if (!src || !dst || !ref) return 2;
        uint32_t v=7;
        for (size_t i=0; i<n; i++) { v=v*1664525u+1013904223u; src[i]=v>>24; }
        if (duo_lite_rotate(dst,op,H,W,src,ip,W-1,H,1,1) ||
            duo_lite_rotate(dst,1,H,W,src,ip,W,H,1,1)) return 3;
        for (int gl=0; gl<2; gl++) for (int bgra=0; bgra<2; bgra++) {
            memset(dst, 0xab, m); memset(ref, 0xab, m);
            for (int y=0; y<W; y++) for (int x=0; x<H; x++) {
                uint8_t *s=src+(gl?H-1-x:x)*ip+(W-1-y)*4, *d=ref+y*op+x*4;
                memcpy(d,s,4);
                if (gl && !bgra) { d[0]=s[2]; d[2]=s[0]; }
            }
            if (!duo_lite_rotate(dst,op,H,W,src,ip,W,H,gl,bgra) ||
                memcmp(ref,dst,m)) return 4;
        }
        free(src); free(dst); free(ref);
    }
    puts("PASS: 8 full frames, including row padding");
    return 0;
}

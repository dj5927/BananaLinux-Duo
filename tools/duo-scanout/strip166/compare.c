#include <stdint.h>
#include <assert.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#define duo_lite_rotate reference
#define duo_store old_store
#define duo_load old_load
#include "original.h"
#undef duo_store
#undef duo_load
#undef duo_lite_rotate
#undef DUOLITE_NEON_H
#include "duolite-neon.h"

int main(void){
    unsigned count=0;
    for(int scale=1;scale<=2;scale++){
        int w=1920/scale,h=1080/scale;
        for(int pad=0;pad<4;pad++){
            int ip=w*4+pad*12,op=4320+pad*32;
            size_t src=(size_t)ip*h+64,dst=(size_t)op*1920+64;
            uint8_t *in=malloc(src),*a=malloc(dst),*b=malloc(dst);
            assert(in&&a&&b);
            uint32_t seed=8531;
            for(size_t i=0;i<src;i++){seed=seed*1664525u+1013904223u;in[i]=seed>>24;}
            for(int gl=0;gl<=1;gl++)for(int bgra=0;bgra<=1;bgra++){
                memset(a,0xea,dst);memset(b,0xea,dst);
                int x=reference(a+pad,op,1080,1920,in+pad,ip,w,h,gl,bgra);
                int y=duo_lite_rotate(b+pad,op,1080,1920,in+pad,ip,w,h,gl,bgra);
                assert(x==y && x==(scale==1||gl) && memcmp(a,b,dst)==0);
                count++;
            }
            free(in);free(a);free(b);
        }
    }
    printf("PASS %u ARM64 original/candidate comparisons including guards\n",count);
    return 0;
}

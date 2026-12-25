#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "saturn-2x.h"
int main(void) {
    for (int pad=0;pad<2;pad++) {
        int ip=3840+pad*48,op=4320+pad*96;
        size_t n=540*ip,m=1920*op;
        unsigned char *src=malloc(n), *dst=malloc(m), *ref=malloc(m);
        if(!src||!dst||!ref) return 2;
        unsigned v=0x71;
        for(size_t i=0;i<n;i++){v=1664525u*v+1013904223u;src[i]=v>>24;}
        if(saturn_expand(dst,op,1080,1920,src,ip,959,540,1) ||
           saturn_expand(dst,op,1080,1920,src,3839,960,540,1) ||
           saturn_expand(dst,4319,1080,1920,src,ip,960,540,1) ||
           saturn_expand(dst,op,1920,1080,src,ip,960,540,1))return 3;
        for(int bgra=0;bgra<=1;bgra++){
            memset(dst,0x91,m);memset(ref,0x91,m);
            for(int y=0;y<1920;y++)for(int x=0;x<1080;x++){
                unsigned char *s=src+(539-x/2)*ip+(959-y/2)*4,*d=ref+y*op+x*4;
                memcpy(d,s,4);
                if(!bgra){d[0]=s[2];d[2]=s[0];}
            }
            if(!saturn_expand(dst,op,1080,1920,src,ip,960,540,bgra)||memcmp(ref,dst,m))return 4;
        }
        free(src);free(dst);free(ref);
    }
    puts("PASS 8294400 pixels, padding, BGRA/RGBA, invalid pitch and geometry");
}

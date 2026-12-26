#include "old.h"
#include "new.inc"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

static double ms(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC,&t);
    return t.tv_sec*1000.+t.tv_nsec*1.e-6;
}
static int cmp(const void *a,const void *b) {
    double x=*(const double*)a, y=*(const double*)b;
    return (x>y)-(x<y);
}
static void compare(unsigned w,unsigned h,unsigned aw,unsigned ah,unsigned bpp,int top,int bench) {
    size_t stride=w*bpp+3,n=stride*h;
    uint8_t *in=malloc(n+1);
    assert(in);
    for(size_t i=0;i<=n;i++)in[i]=(i*109u+(i>>7)*17u+(i>>11))&255;
    struct duo_fbneo_frame src={in+1,stride,n,w,h,bpp,aw,ah};
    unsigned x=top?1080:1280,y=top?1920:960;
    size_t pitch=x*4+13,bytes=pitch*y;
    uint8_t *a=malloc(bytes+64),*b=malloc(bytes+64);
    assert(a&&b);
    memset(a,0x5c,bytes+64);memset(b,0x5c,bytes+64);
    struct duo_fbneo_surface out={a+13,pitch,bytes,x,y},neo=out;
    neo.pixels=b+13;
    int panel=top?DUO_FBNEO_TOP_NATIVE270:DUO_FBNEO_BOTTOM_NATIVE0;
    double times[2][11];
    for(int i=0;i<(bench?11:1);i++){
        in[1+(i*151)%n]^=0x55;
        for(int j=0;j<2;j++){
            int next=(i+j)&1;
            double start=ms();
            int ok=next?candidate(DUO_FBNEO_LITE,panel,&src,&neo):duo_fbneo_draw(DUO_FBNEO_LITE,panel,&src,&out);
            times[next][i]=ms()-start;
            assert(ok);
        }
        assert(!memcmp(a,b,bytes+64));
    }
    if(bench){
        for(int k=0;k<2;k++)qsort(times[k],11,sizeof(double),cmp);
        printf("%s %u-bit median ms %.3f -> %.3f\n",top?"top":"bottom",bpp*8,times[0][5],times[1][5]);
    }
    neo.size--;
    assert(!candidate(DUO_FBNEO_LITE,panel,&src,&neo));
    neo.size++;src.size--;
    assert(!candidate(DUO_FBNEO_LITE,panel,&src,&neo));
    src.size++;src.aspect_w=ah;
    assert(!candidate(DUO_FBNEO_LITE,panel,&src,&neo));
    free(in);free(a);free(b);
}
int main(void){
    for(int top=0;top<=1;top++)for(int b=2;b<=4;b+=2){
        compare(224,320,3,4,b,top,1);
        compare(240,384,5,8,b,top,0);
        compare(231,313,1,2,b,top,0);
        compare(1,1,2,3,b,top,0);
        compare(1379,1113,999,1000,b,top,0);
        compare(512,512,1,1024,b,top,0);
    }
    puts("PASS 24 cases, 64 frame pairs, alignment, padding, guard bytes, size and aspect rejection");
}

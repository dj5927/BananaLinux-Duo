#define _POSIX_C_SOURCE 200809L
#include "pc98-portrait-tile.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
static void original(void *out,int op,int pw,int ph,const void *in,int ip,int w,int h,int gl,int bgra){
    int fw=ph,fh=(int)((long long)ph*h/w),left,top,x,y;
    if(fh>pw){fh=pw;fw=(int)((long long)pw*w/h);}
    if(fw<1)fw=1;
    if(fh<1)fh=1;
    left=(ph-fw)/2;top=(pw-fh)/2;
    for(y=0;y<ph;y++)for(x=0;x<pw;x++){
        int rx=ph-1-y-left,ry=x-top;
        uint32_t pixel=0;
        if(rx>=0&&ry>=0&&rx<fw&&ry<fh){
            int sx=(int)((long long)rx*w/fw),sy=(int)((long long)ry*h/fh);
            if(gl)sy=h-1-sy;
            memcpy(&pixel,(const unsigned char*)in+(size_t)sy*ip+(size_t)sx*4,4);
            if(gl&&!bgra)pixel=(pixel&0xff00ff00u)|((pixel&255u)<<16)|((pixel>>16)&255u);
        }
        memcpy((unsigned char*)out+(size_t)y*op+x*4,&pixel,4);
    }
}
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec/1e9;}
static void test(int pw,int ph,int w,int h,int gl,int bgra,int bench){
    int ip=w*4+8,op=pw*4+12;
    size_t ins=(size_t)ip*h,outs=(size_t)op*ph;
    unsigned char *in=malloc(ins),*a=malloc(outs),*b=malloc(outs);assert(in&&a&&b);
    for(size_t i=0;i<ins;i++)in[i]=rand();
    memset(a,0x55,outs);memset(b,0x55,outs);
    original(a,op,pw,ph,in,ip,w,h,gl,bgra);
    assert(banana_portrait_tile(b,op,pw,ph,in,ip,w,h,gl,bgra));assert(!memcmp(a,b,outs));
    if(bench){double s=now();for(int i=0;i<12;i++)original(a,op,pw,ph,in,ip,w,h,gl,bgra);double old=now()-s;s=now();for(int i=0;i<12;i++)banana_portrait_tile(b,op,pw,ph,in,ip,w,h,gl,bgra);double n=now()-s;assert(!memcmp(a,b,outs));printf("%dx%d->%dx%d gl=%d bgra=%d old %.2fms tile %.2fms %.2fx\n",w,h,pw,ph,gl,bgra,old*1000/12,n*1000/12,old/n);}
    free(in);free(a);free(b);
}
int main(void){
    srand(7);
    for(int i=0;i<50;i++)test(1+rand()%257,1+rand()%293,1+rand()%191,1+rand()%199,i%2,(i/2)%2,0);
    for(int i=0;i<4;i++)test(1080,1920,1920,1080,i%2,i/2,1);
    test(1080,1920,640,480,0,0,1);
    puts("PASS 55 bit-exact portrait fixtures including pitch padding, GL orientation and BGRA");
}

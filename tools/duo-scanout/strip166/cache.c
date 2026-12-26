/* Source-only, 64-byte lines, four-way LRU. No simulated device timings. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
static const uint8_t *base;
static unsigned tags[256][4],sets,misses,reads;
static void access_line(unsigned line){
    unsigned *set=tags[line%sets],i=0;
    for(;i<4 && set[i]!=line;i++){}
    if(i==4){misses++;i=3;}
    for(;i;i--)set[i]=set[i-1];
    set[0]=line;
}
static void trace(const uint8_t *p){
    unsigned start=p-base;
    reads++;
    access_line(start/64);
    if(start/64!=(start+15)/64)access_line((start+15)/64);
}
#define main compare_main
#include "compare.c"
#undef main
int main(void){
    uint8_t *in=calloc(1080,8000),*out=calloc(1920,4320);
    assert(in&&out);
    base=in;
    for(sets=128;sets<=256;sets*=2)
    for(int scale=1;scale<=2;scale++)
    for(int pad=0;pad<=64;pad+=32){
        unsigned before=0;
        for(int version=0;version<2;version++){
            int w=1920/scale,h=1080/scale;
            memset(tags,255,sizeof tags);misses=reads=0;
            int ok=(version?duo_lite_rotate:reference)(out,4320,1080,1920,in,w*4+pad,w,h,1,1);
            assert(ok&&reads==(unsigned)w*h/4);
            if(!version)before=misses;
            else{
                printf("%uKiB %dx%d pad=%d reads=%u source misses %u -> %u\n",
                    sets/4,w,h,pad,reads,before,misses);
                assert(misses<=before);
            }
        }
    }
    free(in);free(out);return 0;
}

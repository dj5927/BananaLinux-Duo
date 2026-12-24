#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include "vidsoft.h"
#include "banana-vdp1-tail.h"
extern u8 *vdp1frontframebuffer,*vdp1backframebuffer;
static uint8_t front[BANANA_V1FB_BYTES],back[BANANA_V1FB_BYTES];
int main(){
    vdp1frontframebuffer=front;vdp1backframebuffer=back;
    u8 *f,*b;assert(BananaVidsoftVdp1StateBuffers(&f,&b)&&f==front&&b==back);
    memset(front,0x12,sizeof front);memset(back,0x34,sizeof back);
    FILE* fp=tmpfile();assert(fp);assert(fwrite("state",1,5,fp)==5);
    assert(!BananaV1FBWrite(fp,front,back));long movie=ftell(fp);
    assert(movie==5+BANANA_V1FB_TAIL&&fwrite("movie",1,5,fp)==5);long total=ftell(fp);
    memset(front,0,sizeof front);memset(back,0,sizeof back);assert(!fseek(fp,5,SEEK_SET));
    assert(BananaV1FBRead(fp,movie,total,front,back)==1&&ftell(fp)==5);
    for(size_t i=0;i<sizeof front;i++)assert(front[i]==0x12&&back[i]==0x34);
    memset(front,0x77,sizeof front);memset(back,0x88,sizeof back);
    assert(BananaV1FBRead(fp,5,total,front,back)==0&&ftell(fp)==5);
    assert(front[0]==0x77&&back[0]==0x88);
    // Recognized but malformed tail size. Neither logical buffer changes.
    assert(!fseek(fp,5+8,SEEK_SET));uint32_t wrong=1;assert(fwrite(&wrong,4,1,fp)==1);
    assert(!fseek(fp,5,SEEK_SET));
    assert(BananaV1FBRead(fp,movie,total,front,back)==-1&&ftell(fp)==5);
    for(size_t i=0;i<sizeof front;i++)assert(front[i]==0x77&&back[i]==0x88);
    fclose(fp);puts("PASS actual Pirry soft VDP1 buffer accessor + optional state tail: two buffers, legacy, malformed no partial copy");
}

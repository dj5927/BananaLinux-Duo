/* SPDX-License-Identifier: MIT */
#define _POSIX_C_SOURCE 200809L
#include <assert.h>
#include <fcntl.h>
#include <stdlib.h>
#include <utime.h>
#include "../../buildroot/duolite-game-hud.h"

enum { LANDSCAPE_W=1920, STRIP_H=216, LOGICAL_PITCH=LANDSCAPE_W+7,
       NATIVE_PITCH=STRIP_H+7 };
static uint32_t logical[STRIP_H][LOGICAL_PITCH];
static uint32_t native[LANDSCAPE_W][NATIVE_PITCH];
static void rect(void *pixels,int x,int y,int w,int h,uint32_t rgb)
{
    uint32_t (*p)[LOGICAL_PITCH]=pixels;
    assert(x>=0&&y>=0&&w>0&&h>0&&x+w<=LANDSCAPE_W&&y+h<=STRIP_H);
    for (int i=y;i<y+h;i++) for (int j=x;j<x+w;j++) p[i][j]=0xff000000|rgb;
}

static void write_event(const char *path,const char *msg,int age)
{
    char scratch[256];
    assert(snprintf(scratch,sizeof scratch,"%s.new",path)<(int)sizeof scratch);
    FILE *f=fopen(scratch,"w");
    assert(f&&fputs(msg,f)>=0&&!fclose(f));
    struct timespec t[2];
    assert(!clock_gettime(CLOCK_REALTIME,t));
    t[0].tv_sec-=age;
    t[1]=t[0];
    assert(!utimensat(AT_FDCWD,scratch,t,0)&&!rename(scratch,path));
}

int main(int argc,char **argv)
{
    assert(argc==2);
    const char *path=argv[1];
    struct banana_hud state={0};
    write_event(path,"volume 22\n",3);
    assert(!banana_hud_poll(&state,path,1000)&&!state.until);
    write_event(path,"volume 20\n",0);
    assert(!banana_hud_poll(&state,path,1020)&&!state.until); /* bounded poll */
    assert(banana_hud_poll(&state,path,1050)&&state.percent==20&&state.until>1050);
    const int64_t old_until=state.until;
    write_event(path,"brightness 24\n",0);
    assert(!banana_hud_poll(&state,path,1100)&&state.until==old_until);
    write_event(path,"volume 100\n",0);
    assert(banana_hud_poll(&state,path,1150)&&state.percent==100&&state.until>old_until);
    write_event(path,"volume 11 tail\n",0);
    assert(!banana_hud_poll(&state,path,1200)&&state.percent==100);
    write_event(path,"volume 101\n",0);
    assert(!banana_hud_poll(&state,path,1250)&&state.percent==100);
    write_event(path,"volume 0\n",0);
    assert(banana_hud_poll(&state,path,1300)&&state.percent==0);
    assert(banana_hud_poll(&state,path,4000)&&!state.until);
    assert(!banana_hud_poll(&state,path,4050)&&!state.until); /* inode consumed */
    write_event(path,"volume 50\n",1);
    assert(banana_hud_poll(&state,path,4100)&&state.until<=4600);
    write_event(path,"volume 31\n",-5);
    assert(!banana_hud_poll(&state,path,4150)&&state.percent==50); /* future rejected */

    banana_hud_fast(rect,logical,LANDSCAPE_W);
    unsigned bright=0,dark=0;
    for (int y=0;y<STRIP_H;y++) for (int x=0;x<LANDSCAPE_W;x++) {
        uint32_t c=logical[y][x];
        if (!c) continue;
        assert(x>LANDSCAPE_W-120 && y<85);
        assert(c==0xffffeea0 || c==0xff17161c);
        if (c==0xffffeea0) ++bright; else ++dark;
    }
    assert(bright && dark && !logical[48][1840] && !logical[21][1900]);
    banana_hud_volume(rect,logical,LANDSCAPE_W,100);
    assert(logical[24][960]);  /* top-center pill while FF stays top-right */
    assert(!banana_hud_strip270(&logical[0][0],LANDSCAPE_W-1,&native[0][0],NATIVE_PITCH,LANDSCAPE_W,STRIP_H));
    assert(banana_hud_strip270(&logical[0][0],LOGICAL_PITCH,&native[0][0],NATIVE_PITCH,LANDSCAPE_W,STRIP_H));
    for (int x=0;x<LANDSCAPE_W;x++) {
        assert(!native[x][STRIP_H]); /* no pitch padding writes */
        for (int y=0;y<STRIP_H;y++) assert(logical[y][x]==native[LANDSCAPE_W-1-x][y]);
    }
    assert(!unlink(path));
    puts("Duo Lite HUD: volume receipt freshness/repeat/expiry, transparent top-right FF, top-center volume, exact 270-degree scanout passed");
    return 0;
}

/* SPDX-License-Identifier: GPL-3.0-or-later */
#include "fbneo-dual-picture.h"
#include <assert.h>
#include <stdlib.h>
#include <stdio.h>
static uint32_t pixel(const struct duo_fbneo_surface *p,unsigned x,unsigned y)
{ uint32_t v;memcpy(&v,p->pixels+y*p->stride+x*4,4);return v; }
static void surface(struct duo_fbneo_surface *s,unsigned w,unsigned h)
{ *s=(struct duo_fbneo_surface){NULL,w*4+12,(w*4+12)*h,w,h};s->pixels=malloc(s->size);assert(s->pixels);memset(s->pixels,0x7b,s->size); }
static uint32_t top(const struct duo_fbneo_surface *s,unsigned x,unsigned y) { return pixel(s,y,1919-x); }
int main(void)
{
 uint32_t raw[4*8];for(unsigned y=0;y<8;++y) for(unsigned x=0;x<4;++x)raw[y*4+x]=0xff000000u|(y<<8)|x;
 struct duo_fbneo_frame f={(const uint8_t*)raw,16,sizeof raw,4,8,4,3,4};
 struct duo_fbneo_surface a,b;surface(&a,1080,1920);surface(&b,1280,960);
 struct duo_fbneo_view v;assert(duo_fbneo_fit(&f,&v));
 assert(v.w==1280 && v.h==1706 && v.x==0 && v.y==167);
 for(int board=0;board<=2;++board) {
   assert(duo_fbneo_draw(board,DUO_FBNEO_TOP_NATIVE270,&f,&a));
   assert(duo_fbneo_draw(board,DUO_FBNEO_BOTTOM_NATIVE0,&f,&b));
   for(unsigned y=0;y<2040;++y) for(unsigned x=0;x<1280;++x) {
     uint32_t p=y<1080?top(&a,x+320,y):pixel(&b,x,y-1080);
     uint32_t want=(y<v.y||y>=v.y+v.h)?0xff000000u:raw[duo_fbneo_sample(y-v.y,v.h,8)*4+duo_fbneo_sample(x,v.w,4)];
     assert(p==want);
   }
   assert(top(&a,319,500)==0xff000000u && top(&a,1600,500)==0xff000000u);
   for(unsigned y=0;y<a.h;++y) for(unsigned i=a.w*4;i<a.stride;++i)assert(a.pixels[y*a.stride+i]==0x7b);
   for(unsigned y=0;y<b.h;++y) for(unsigned i=b.w*4;i<b.stride;++i)assert(b.pixels[y*b.stride+i]==0x7b);
 }
 memset(a.pixels,0x7b,a.size);
 f.aspect_w=4;f.aspect_h=3;assert(!duo_fbneo_draw(0,0,&f,&a));
 assert(a.pixels[0]==0x7b);f.aspect_w=3;f.aspect_h=4;
 assert(!duo_fbneo_draw(99,0,&f,&a));assert(!duo_fbneo_draw(0,99,&f,&a));
 a.size--;assert(!duo_fbneo_draw(0,0,&f,&a));a.size++;
 f.size--;assert(!duo_fbneo_draw(0,0,&f,&a));f.size++;
 uint16_t rgb565[32];for(unsigned i=0;i<32;++i)rgb565[i]=0xf800;
 f=(struct duo_fbneo_frame){(uint8_t*)rgb565,8,sizeof rgb565,4,8,2,1,3};
 assert(duo_fbneo_fit(&f,&v));assert(v.h==2040 && v.w==680 && v.x==300);
 assert(duo_fbneo_draw(0,0,&f,&a)&&duo_fbneo_draw(0,1,&f,&b));
 assert(top(&a,620,1079)==0xffff0000u&&pixel(&b,300,0)==0xffff0000u);
 assert(top(&a,619,1079)==0xff000000u&&pixel(&b,299,0)==0xff000000u);
 free(a.pixels);free(b.pixels);puts("PASS: three exact profiles, continuous seam, native270, aspect, XRGB/RGB565 and bounds");
}

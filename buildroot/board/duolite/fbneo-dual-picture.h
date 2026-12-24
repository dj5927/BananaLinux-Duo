/* SPDX-License-Identifier: GPL-3.0-or-later
 * Dormant geometry/render primitive: no DRM, no lease grant, no IPC.
 * Input is the already-upright FBNeo software frame (arcade_picture_copy).
 * Source/display orientation is not inferred solely from width/height.
 */
#ifndef BANANA_DUO_FBNEO_DUAL_PICTURE_H
#define BANANA_DUO_FBNEO_DUAL_PICTURE_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

enum duo_fbneo_panel { DUO_FBNEO_TOP_NATIVE270, DUO_FBNEO_BOTTOM_NATIVE0 };
enum duo_fbneo_profile { DUO_FBNEO_LITE, DUO_FBNEO_DUO, DUO_FBNEO_PLUS };
struct duo_fbneo_view { unsigned w,h,x,y; };
struct duo_fbneo_frame {
 const uint8_t *pixels; size_t stride,size;
 unsigned w,h,bpp; /* RGB565 or XRGB8888 */
 unsigned aspect_w,aspect_h; /* upright board pixel aspect, rational */
};
struct duo_fbneo_surface {
 uint8_t *pixels; size_t stride,size; unsigned w,h;
};

static inline bool duo_fbneo_fit(const struct duo_fbneo_frame *f, struct duo_fbneo_view *v)
{
 /* Physical panel pixel axes differ; use shared 1280x2040 logical area.
    Centre in both dimensions. Never distort the upright board aspect.
    Exactly one continuous source-to-canvas sample map spans the seam. */
 if (!f || !v || !f->pixels || !f->w || !f->h || f->w>4096 || f->h>4096 ||
     (f->bpp!=2 && f->bpp!=4) || !f->aspect_w || !f->aspect_h ||
     f->aspect_w>=f->aspect_h || f->aspect_h>4096 || f->stride<(size_t)f->w*f->bpp ||
     f->stride>SIZE_MAX/f->h || f->size < f->stride*f->h)
   return false;
 unsigned w=1280, h=(unsigned)((uint64_t)1280*f->aspect_h/f->aspect_w);
 if (h>2040) { h=2040; w=(unsigned)((uint64_t)2040*f->aspect_w/f->aspect_h); }
 if (!w || !h || h<=960) return false;
 *v=(struct duo_fbneo_view){w,h,(1280-w)/2,(2040-h)/2};
 /* Both parts must be occupied; otherwise retain single-screen fit. */
 return v->y<1080 && v->y+v->h>1080;
}
static inline unsigned duo_fbneo_sample(unsigned i,unsigned to,unsigned from)
{ return (unsigned)(((uint64_t)(2*i+1)*from)/(2*(uint64_t)to)); }

static inline uint32_t duo_fbneo_color(const uint8_t *in,unsigned bpp)
{
 if(bpp==4) { uint32_t p; memcpy(&p,in,4); return p|0xff000000u; }
 uint16_t p; memcpy(&p,in,2);
 unsigned r=p>>11,g=(p>>5)&63,b=p&31;
 return 0xff000000u|((r<<3|r>>2)<<16)|((g<<2|g>>4)<<8)|(b<<3|b>>2);
}
/* Pure pixel renderer; caller must validate exact board, frame identity,
   panel ownership and generation first. Caller provides distinct owned
   buffers. Never writes an invalid geometry or any unmapped padding. */
static inline bool duo_fbneo_draw(enum duo_fbneo_profile profile,
 enum duo_fbneo_panel panel,const struct duo_fbneo_frame *src,
 struct duo_fbneo_surface *out)
{
 struct duo_fbneo_view v;
 if(profile!=DUO_FBNEO_LITE && profile!=DUO_FBNEO_DUO && profile!=DUO_FBNEO_PLUS) return false;
 if(!out || !out->pixels || !duo_fbneo_fit(src,&v)) return false;
 bool top=panel==DUO_FBNEO_TOP_NATIVE270;
 if(!top && panel!=DUO_FBNEO_BOTTOM_NATIVE0) return false;
 if(out->w!=(top?1080u:1280u) || out->h!=(top?1920u:960u) ||
    out->stride<(size_t)out->w*4 || out->stride>SIZE_MAX/out->h ||
    out->size<out->stride*out->h) return false;
 /* Map each display axis once, not two 64-bit divisions for each
    of nearly 3.3 million pixels per displayed pair. */
 int col[1280],row[1920];
 const unsigned margin=top?320:0;
 for(unsigned px=0;px<out->w;px++){
   const unsigned logical=px;
   const unsigned lo=top?v.y:margin+v.x, span=top?v.h:v.w;
   col[px]=(logical>=lo&&logical<lo+span)?(int)duo_fbneo_sample(logical-lo,span,top?src->h:src->w):-1;
 }
 for(unsigned py=0;py<out->h;py++){
   const unsigned logical=top?1919-py:1080+py;
   const unsigned lo=top?margin+v.x:v.y,span=top?v.w:v.h;
   row[py]=(logical>=lo&&logical<lo+span)?(int)duo_fbneo_sample(logical-lo,span,top?src->w:src->h):-1;
 }
 for(unsigned py=0;py<out->h;++py){
   uint8_t* outrow=out->pixels+(size_t)py*out->stride;
   for(unsigned px=0;px<out->w;++px){
     uint32_t p=0xff000000u;
     if(row[py]>=0&&col[px]>=0){
       const unsigned sx=top?row[py]:col[px], sy=top?col[px]:row[py];
       p=duo_fbneo_color(src->pixels+(size_t)sy*src->stride+(size_t)sx*src->bpp,src->bpp);
     }
     memcpy(outrow+(size_t)px*4,&p,4);
   }
 }
 return true;
}
#endif

/* SPDX-License-Identifier: Zlib */
#pragma once
#include "duolite-neon.h"

/* 960x540 GL -> portrait 1080x1920. Expand the four transposed lanes
 * in registers, with no intermediate full-size framebuffer. */
#if defined(__aarch64__) && defined(__ARM_NEON) && defined(__AARCH64EL__)
static inline void saturn_store2(uint8_t *dst, int pitch, uint64x2_t pair)
{
    uint32x4_t v = vreinterpretq_u32_u64(pair);
    uint32x4_t lo = vzip1q_u32(v,v), hi = vzip2q_u32(v,v);
    for (int row=0; row<2; row++) {
        vst1q_u8(dst, vreinterpretq_u8_u32(lo));
        vst1q_u8(dst+16, vreinterpretq_u8_u32(hi));
        if (!row) dst += pitch;
    }
}
#endif
static inline int saturn_expand(void *out, int op, int pw, int ph,
                              const void *in, int ip, int w, int h, int bgra)
{
#if defined(__aarch64__) && defined(__ARM_NEON) && defined(__AARCH64EL__)
    if (!out || !in || op<4320 || ip<3840 || pw!=1080 || ph!=1920 ||
        w!=960 || h!=540) return 0;
    for (int x=0; x<w; x+=4) {
        for (int y=0; y<h; y+=4) {
            const uint8_t *s=(const uint8_t *)in+(size_t)(h-1-y)*ip;
            const uint8_t *p=s+(w-4-x)*4;
            uint32x4_t a=duo_load(p,!bgra), b=duo_load(p-ip,!bgra);
            uint32x4_t c=duo_load(p-2*(ptrdiff_t)ip,!bgra), e=duo_load(p-3*(ptrdiff_t)ip,!bgra);
            uint64x2_t ab0=vreinterpretq_u64_u32(vzip1q_u32(a,b));
            uint64x2_t ab1=vreinterpretq_u64_u32(vzip2q_u32(a,b));
            uint64x2_t ce0=vreinterpretq_u64_u32(vzip1q_u32(c,e));
            uint64x2_t ce1=vreinterpretq_u64_u32(vzip2q_u32(c,e));
            uint8_t *d=(uint8_t *)out+(size_t)(2*x)*op+y*8;
            saturn_store2(d,op,vzip2q_u64(ab1,ce1));
            saturn_store2(d+2*(size_t)op,op,vzip1q_u64(ab1,ce1));
            saturn_store2(d+4*(size_t)op,op,vzip2q_u64(ab0,ce0));
            saturn_store2(d+6*(size_t)op,op,vzip1q_u64(ab0,ce0));
        }
    }
    return 1;
#else
    return 0;
#endif
}

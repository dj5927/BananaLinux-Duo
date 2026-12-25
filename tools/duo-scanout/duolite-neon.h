/* SPDX-License-Identifier: Zlib */
#ifndef DUOLITE_NEON_H
#define DUOLITE_NEON_H
#include <stdint.h>
#include <stddef.h>
#if defined(__aarch64__) && defined(__ARM_NEON) && defined(__AARCH64EL__)
#include <arm_neon.h>
/* Four neighbouring source columns become four scanout rows. Preserve
 * alpha and green, swapping red/blue only for RGBA GL readbacks. */
static inline uint32x4_t duo_load(const uint8_t *src, int swizzle)
{
    uint32x4_t v = vreinterpretq_u32_u8(vld1q_u8(src));
    if (swizzle) {
        uint32x4_t rot = vsriq_n_u32(vshlq_n_u32(v, 16), v, 16);
        v = vbslq_u32(vdupq_n_u32(0x00ff00ffu), rot, v);
    }
    return v;
}
static inline void duo_store(uint8_t *dst, uint64x2_t v)
{
    vst1q_u8(dst, vreinterpretq_u8_u64(v));
}
#endif

/* Call only for the Lite DSI-1 270 degree lease and disjoint buffers. */
static inline int duo_lite_rotate(void *out, int op, int pw, int ph,
    const void *in, int ip, int w, int h, int gl, int bgra)
{
#if defined(__aarch64__) && defined(__ARM_NEON) && defined(__AARCH64EL__)
    const ptrdiff_t step = gl ? -(ptrdiff_t)ip : ip;
    const int swizzle = gl && !bgra;
    if (!out || !in || pw != 1080 || ph != 1920 || w != ph || h != pw ||
        op < 4320 || ip < 7680) return 0;
    for (int y = 0; y < ph; y += 4) {
        uint8_t *d = (uint8_t *)out + (size_t)y * op;
        for (int x = 0; x < pw; x += 4) {
            const uint8_t *s = (const uint8_t *)in +
                (size_t)(gl ? h - 1 - x : x) * ip + (w - 4 - y) * 4;
            uint32x4_t a = duo_load(s, swizzle), b = duo_load(s + step, swizzle);
            uint32x4_t c = duo_load(s + 2*step, swizzle), e = duo_load(s + 3*step, swizzle);
            uint64x2_t ab0 = vreinterpretq_u64_u32(vzip1q_u32(a,b));
            uint64x2_t ab1 = vreinterpretq_u64_u32(vzip2q_u32(a,b));
            uint64x2_t ce0 = vreinterpretq_u64_u32(vzip1q_u32(c,e));
            uint64x2_t ce1 = vreinterpretq_u64_u32(vzip2q_u32(c,e));
            duo_store(d, vzip2q_u64(ab1, ce1));
            duo_store(d + op, vzip1q_u64(ab1, ce1));
            duo_store(d + 2*(size_t)op, vzip2q_u64(ab0, ce0));
            duo_store(d + 3*(size_t)op, vzip1q_u64(ab0, ce0));
            d += 16;
        }
    }
    return 1;
#else
    (void)out; (void)op; (void)pw; (void)ph; (void)in;
    (void)ip; (void)w; (void)h; (void)gl; (void)bgra;
    return 0;
#endif
}
#endif

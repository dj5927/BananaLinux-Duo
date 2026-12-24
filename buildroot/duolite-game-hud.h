/* SPDX-License-Identifier: MIT
 * Owner-rendered Lite HUD. Consumers poll the daemon's read-only event file.
 * No display acquisition, volume changes, wall clock lifetime or DRM calls. */
#ifndef BANANA_DUOLITE_GAME_HUD_H
#define BANANA_DUOLITE_GAME_HUD_H
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

struct banana_hud {
    int64_t check, until;
    struct timespec seen;
    ino_t inode;
    int percent;
};
typedef void (*banana_hud_rect)(void *, int, int, int, int, uint32_t);

static inline int64_t banana_hud_ms(struct timespec t)
{
    return (int64_t)t.tv_sec * 1000 + t.tv_nsec / 1000000;
}

/* Use freshness at receipt, then monotonic time. A newer brightness event
 * never replaces the still-visible volume card. One poll per 50 ms. */
static inline int banana_hud_poll(struct banana_hud *s, const char *path, int64_t now)
{
    const int was = s->until != 0, old_pct = s->percent;
    if (now >= s->until) s->until = 0;
    if (now >= s->check) {
        struct stat st;
        s->check = now + 50;
        if (!stat(path, &st) && S_ISREG(st.st_mode) &&
            (st.st_ino != s->inode || st.st_mtim.tv_sec != s->seen.tv_sec ||
             st.st_mtim.tv_nsec != s->seen.tv_nsec)) {
            FILE *f = fopen(path, "r");
            if (f) {
                struct timespec wall;
                char what[16], extra;
                int percent;
                /* The producer replaces this file atomically: read metadata
                 * from the same inode as the payload, not the pre-check. */
                if (!fstat(fileno(f), &st) && !clock_gettime(CLOCK_REALTIME, &wall)) {
                    const int64_t age = banana_hud_ms(wall) - banana_hud_ms(st.st_mtim);
                    s->inode = st.st_ino;
                    s->seen = st.st_mtim;
                    if (age >= 0 && age < 1500 && st.st_size > 0 && st.st_size <= 24 &&
                        fscanf(f, "%15s %3d %c", what, &percent, &extra) == 2 &&
                        !strcmp(what, "volume") && percent >= 0 && percent <= 100) {
                        s->percent = percent;
                        s->until = now + 1500 - age;
                    }
                }
                fclose(f);
            }
        }
    }
    return was != (s->until != 0) || (s->until && old_pct != s->percent);
}

/* Logical landscape, origin top left. A host can render these same spans
 * into its CPU canvas, scene graph or active GL framebuffer. */
static inline void banana_hud_volume(banana_hud_rect rect, void *ctx, int width, int percent)
{
    static const uint16_t digits[] = {0x7b6f, 0x2492, 0x73e7, 0x73cf, 0x5bc9,
                                     0x79cf, 0x79ef, 0x7249, 0x7bef, 0x7bcf};
    const int u = width / 320, x = (width - 132*u) / 2, y = 4*u;
    const uint32_t ink = 0x191820, light = 0xffe68a;
    if (!u || percent < 0 || percent > 100) return;
#define HR(X,Y,W,H,C) rect(ctx,x+(X)*u,y+(Y)*u,(W)*u,(H)*u,C)
    HR(0,0,132,19,0xf1ede2);
    HR(1,1,130,17,ink);
    HR(5,7,3,5,light); HR(8,6,2,7,light);
    HR(10,5,2,9,light); HR(12,4,2,11,light);
    if (percent) { HR(16,7,1,5,light); HR(18,6,1,7,light); }
    for (int i = 0; i < 10; i++)
        rect(ctx,x+(24+8*i)*u,y+7*u,6*u,5*u,
             i < (percent+5)/10 ? light : 0x5c554c);
    for (int i = 0, div = 100; i < 3; i++, div /= 10) {
        unsigned d;
        if (div > percent && i != 2) continue;
        d = digits[percent / div % 10];
        for (int k = 0; k < 15; k++)
            if (d & (1U << (14-k))) HR(104+5*i+k%3,7+k/3,1,1,light);
    }
    HR(123,7,1,1,light); HR(126,11,1,1,light);
    for (int i = 0; i < 4; i++) HR(127-i,7+i,1,1,light);
#undef HR
}

/* Real measured rate (tenths), bare white digits with black stroke.
 * No panel or badge, no letters; all consumers share the same glyphs.
 * A negative value means unavailable/off. Never manufacture a rate. */
static inline int banana_hud_fps_value(int emu_x10, int game_x10)
{
    if (emu_x10 < 0) return -1;
    return game_x10 >= 0 && emu_x10 >= 15 && game_x10 <= emu_x10-15
        ? game_x10 : emu_x10;
}
static inline void banana_hud_fps(banana_hud_rect rect, void *ctx, int width, int fps_x10)
{
    static const uint16_t glyph[] = {0x7b6f,0x2492,0x73e7,0x73cf,0x5bc9,
                                    0x79cf,0x79ef,0x7249,0x7bef,0x7bcf};
    const int u = width / 320, edge = u > 2 ? u/3 : 1;
    char text[20];
    if (!rect || u < 1 || fps_x10 < 0) return;
    snprintf(text,sizeof text,"%d.%d",fps_x10/10,fps_x10%10);
    for (int pass=0; pass<2; pass++) {
        int x=5*u;
        int e=pass?0:edge;
        uint32_t rgb=pass?0xffffff:0x000000;
        for (const char *p=text; *p; p++) {
            unsigned digit;
            if (*p=='.') {
                rect(ctx,x-e,8*u-e,u+2*e,u+2*e,rgb);
                x+=2*u;continue;
            }
            digit=(unsigned)(*p-'0');
            if (digit>9) return;
            for(int k=0;k<15;k++)
                if(glyph[digit] & (1u<<(14-k)))
                    rect(ctx,x+(k%3)*u-e,(4+k/3)*u-e,u+2*e,u+2*e,rgb);
            x+=4*u;
        }
    }
}

/* Bare bright chevrons with a 1/3-stroke dark outline; no filled badge. */
static inline void banana_hud_fast(banana_hud_rect rect, void *ctx, int width)
{
    const int u = width / 640;
    if (!u) return;
    for (int pass = 0; pass < 2; pass++)
        for (int arrow = 0; arrow < 2; arrow++)
            for (int y = 0; y < 16; y++) {
                int dx = y < 8 ? y : 15-y, e = pass ? 0 : u;
                rect(ctx, width - (38-14*arrow-dx)*u-e, (8+y)*u-e,
                     3*u+2*e, u+2*e, pass ? 0xffeea0 : 0x17161c);
            }
}

/* Native DRM is portrait; only the caller's own buffer is touched.
 * Source and destination are distinct. The logical top strip occupies
 * native x=[0,rows), native y reversed, at 1:1 pixel scale. */
static inline int banana_hud_strip270(const uint32_t *from, int logical_pitch,
                                      uint32_t *to, int native_pitch, int width, int rows)
{
    if (!from || !to || width <= 0 || rows <= 0 ||
        logical_pitch < width || native_pitch < rows) return 0;
    for (int y = 0; y < width; y++)
        for (int x = 0; x < rows; x++)
            to[(size_t)y*native_pitch+x] = from[(size_t)x*logical_pitch+width-1-y];
    return 1;
}
#endif

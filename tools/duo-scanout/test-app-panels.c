// Compile with the patched ROCKNIXDS dodakvarter/src include directory.
// Calls the same memory-only scaler as KMS. No DRM device is opened.
#include "plat_kms.c"

int main(void) {
    rowbuf = malloc(1920 * 4);
    if (!rowbuf) return 1;
    for (int i = 0; i < 2; i++) {
        Panel *p = &P[i];
        p->w = i ? 1280 : 1080;
        p->h = i ? 960 : 1920;
        p->scale = 4;
        p->lw = i ? 320 : 480;
        p->lh = i ? 240 : 270;
        Buf b = {.pitch = (p->w + 16) * 4};
        b.map = malloc((size_t)b.pitch * p->h);
        Surf s = {.w = p->lw, .h = p->lh, .pitch = p->lw + 8};
        s.px = calloc((size_t)s.pitch * s.h, 4);
        if (!b.map || !s.px) return 2;
        memset(b.map, 255, (size_t)b.pitch * p->h);
        for (int y = 0; y < s.h; ++y)
            for (int x = 0; x < s.w; ++x)
                s.px[y*s.pitch + x] = y*1024 + x;
        upscale(p, &b, &s);
        for (int y = 0; y < p->h; ++y) {
            for (int x = 0; x < p->w + 16; ++x) {
                int sx = (i ? x : p->h-1-y) / 4;
                int sy = (i ? y : x) / 4;
                uint32_t expected = x >= p->w ? UINT32_MAX : (uint32_t)(sy*1024+sx);
                if (b.map[y*b.pitch/4+x] != expected) return 3+i;
            }
        }
        free(b.map);
        free(s.px);
    }
    free(rowbuf);
    puts("PASS Lite top 270 degrees, lower landscape, both strides and guard columns");
    return 0;
}

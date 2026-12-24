# Duo Lite BananaFront portrait screen effects

Alpha6 pin 1e087ab262b0eacf093eb20a7061b620ce7d7e43 plus patches
through 0024: the checked launcher forces BANANAFRONT_SHADER empty on
Duo Lite; the F menu nevertheless requests original GL shader_init.
The leased 1080x1920 portrait primary is a software-rotated panel-sized
XRGB8888 scanout, not the original GPU/GBM pipeline. The verified alpha5
SquashFS contains RetroArch zfast-lcd/crt and sharp-bilinear GLSL presets,
but no /usr/lib/superdrastic/shaders assets. Those RA assets cannot be
used as BananaFront DSFLIP fragments.

Patch 0025 adds real inexpensive CPU effects in the existing portrait
game blit: LCD grid and CRT scanlines are explicitly labelled CPU and
are simple native logical-screen masks, not the original GPU effects.
Off remains nearest-neighbour, so sharp is not a separate choice here.
Retained source allows switch on a duplicate frame by rendering to a
free scanout buffer, never on the currently shown buffer. Menu/popup
overlay rendering uses the unchanged pure blit. RGDS GLES behavior
and RA are not modified by patch 0025. The BF settings list uses
off/lcd/crt/auto and preserves unavailable stored tokens, showing
effective Off and passing off on launch for a saved unsupported value.
Per game/core > system > global; auto follows the merged system list.
The F menu selection remains session-only, like original RGDS behavior.

The host and AArch64 QEMU fixtures exercise physical rotated coordinates,
LCD versus CRT orientation, reset to off, RGB565, bounds, and 60 iterations
of a 640x480 picture in a 1440x1080 fitted rectangle. Synthetic CPU cost
is not a physical device FPS measurement. The complete pinned BF host
binary and actual AArch64 KMS and menu objects compile. No GPU power,
DRM lease, panel timings or real device test is altered or implied.

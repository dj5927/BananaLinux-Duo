# Duo Lite owner display latency diagnostic

This change is scoped to the exact Duo Lite portrait lease and the existing
immutable owner-local test-only marker. It does not admit a release, OTA,
SM7750 hardware, direct card ownership, or measured physical latency.
Set BANANAFRONT_DUOLITE_GPU_PRE_ROTATE=0 to keep the CPU path even in the owner
test. No normal non-owner profile is activated by the patch.

## Donor comparison

ROCKNIX pinned commit 21d9dc6759cc3016c2e2e7244574c0e6a5a6bcd8,
SM6115 scanout-offload source blob 9ef16f9f, deliberately disables plane
rotation and enables GPU pre-rotation plus scanout scaling. Its runemu source
blob 39d03326 uses the GPU prerotation environment rather than enabling a
hardware plane rotation bit. The local SDE rotator kernel patch matches the
donor but is not evidence of qualified GPU/plane rotation. Do not enable
plane rotation based on its presence.

The inspected Armada Gamescope 0041/0047 changes use independent overlay
composition and retain the last ready overlay rather than waiting for an
overlay to render. SM7750 is a different GPU/display target; do not import
its scanout geometry or claim its measured latency matches Lite.
BananaFront's existing independent HUD worker and short atomic publication
boundary are preserved. No source from either donor was copied into the
adapter.

## Actual changes

The prior Lite path expanded a native frame to panel-sized 1080x1920 XRGB8888
in ordinary RAM rows and copied the whole active output into write-combined
dumb BO memory on the CPU. That can consume much of a 16.67ms refresh
interval. GPU pre-rotation uploads only the native source-sized texture,
uses the existing surfaceless Mesa dma-buf rendering path to write the
exact same unscanned primary BO, and submits the existing top-only atomic
plane request with native fence (or explicit GL completion when unavailable).
No new card fd, GBM/display connection, master operation, hardware plane
rotation, or lower panel access. Refuse an unexpected GPU renderer.

Before a geometry is admitted, draw a generated synthetic (not user/game)
pattern into the actual imported free BO, compare all RGB pixels with the
existing CPU nearest mapping via GL readback, and require an atomic TEST_ONLY
commit of that BO. Cache at most eight successful geometry/format/rectangle
keys to prevent alternating core geometries from repeating readbacks.
Beyond the bounded cache, retain the CPU path. Any init, pixel test, import,
draw, or atomic submission failure falls back to the CPU; the same game
frame is retried after failed GPU submission. Wait and retire all imported
targets and invalidate the CPU rectangle metadata on GPU-to-CPU transitions.
Clear all proof keys on terminal failure and buffer reallocation. The
existing CPU LCD/CRT effects are retained without GPU effects. Normal
XRGB8888 path remains a simple conversion loop, RGB565 converts once per
repeated source row. Existing geometry, bars, pitch, effects and exact
nearest RGB565 expansion are preserved.

## Validation

Build exact pinned source with all existing package patches in a new
scratch, apply 0033 using zero fuzz, then build the regular device target
using the existing cross SDK/CPU flags. Do not overwrite the original
build or root. No additional ELF NEEDED dependencies, interpreter changes,
or RPATH. The combined audio + display candidate must be a separate actual
build with both reviewed patches.

Compile tools/duolite/test-bf-owner-portrait.c on a host with baseline and
candidate duo_portrait.h in baseline/ and candidate/ include directories.
Use cc -O2 -std=gnu11 -Wall -Wextra -Werror -I<scratch> test.c -lm.
The host synthetic test checks 42 exact full-buffer comparisons (all three
effects, RGB565/XRGB8888, dynamic and downscale dimensions, odd pitch and
letterbox). It also checks the GPU nearest coordinate formula and all
65,536 RGB565 reconstructions in host arithmetic. Benchmark cached RAM on
the host is not the device's WC mapping or input-to-photon latency.

Physical acceptance: look for the GPU exact pixel/atomic probe PASS or
explicit CPU retained fallback. Check actual per-frame commit timing,
missed/caught-up vblanks, sustained frame rate, pad response, no corrupted
pixels/geometry, lower-panel HUD and exit/lease handback on same hardware,
game, settings and refresh. Compare CPU opt-out and GPU diagnostic under
the same conditions. Do not claim ROCKNIX/Armada performance equivalence or
normal release admission until measured and independently reviewed.

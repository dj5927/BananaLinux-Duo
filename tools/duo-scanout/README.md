# Lite Saturn frame measurements

The private Lite SDL2 offscreen route opts out of GBM presentation for a
rotated single panel. It reads 1920 x 1080 x 4 bytes per swap and rotates
pixels into the 1080 x 1920 scanout. Each accepted frame also waits for an
exact page-flip acknowledgement. These are costs to measure separately.

The ARM64 helper replaces only the 1:1 rotated copy in the Lite Saturn
experiment. Call it after checking the 270 degree top lease, with
non-overlapping buffers. On zero return keep the existing scaler. Preserve
the HUD, the page-flip checks and upper display ownership. The public build
does not install this experiment. GL readback is still synchronous.

Compile test-neon.c with an AArch64 C11 compiler and run on ARM64 or QEMU.
The test compares every byte of eight frames including stride padding.
Correct pixel output under emulation cannot measure device speed.

Use python3 report.py < pirry-test.log for the private instrumented build.
Only completed groups of frames are included. The flip time includes
submission and acknowledgement. Read time may include earlier GPU work.
Unattributed time includes emulation, other scheduling and any stalls.
Presentation rate alone does not establish emulation speed. Compare the
same game segment with frame skipping off and the same thermal state.

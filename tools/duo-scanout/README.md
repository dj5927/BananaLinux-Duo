# Lite Saturn frame measurements

The private Lite SDL2 offscreen route opts out of GBM presentation for a
rotated single panel. The baseline reads 1920 x 1080 x 4 bytes per swap and rotates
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

## Offline Lite core and launcher checks

Use Python 3.12 or later with tarfile data filtering. In a new working directory
place the source archives from lite-cores.json as PACKAGE.tar.gz (drop the
libretro- prefix), and the separately pinned z8lua.tar.gz. Run
`python3 build-core.py SYSTEM HOST WORK` once per key using the Lite Buildroot
host directory. Run `python3 stage-cores.py WORK REFERENCE ROOT OUTPUT STRIP`
with the .41 systems.conf, an extracted private Lite root, a fresh output path
and the absolute path to aarch64-linux-strip. It builds an overlay only.
Rebuild the image receipt when integrating. Do not use the overlay as an OTA.

The six systems request RetroArch via BananaFront's existing launcher.
This does not qualify their direct BananaFront renderer. PICO-8 selects the
free fake-08 implementation only. MSX includes the C-BIOS profiles only.
No commercial games, BIOS or user content are needed for these checks.

Compile test-core.c with the target toolchain and -ldl. Run the resulting
program under qemu-aarch64 using the image root for the dynamic loader and
libraries and one locally built core path as argument. It checks symbol
resolution, libretro API and metadata only. It loads code, so use it only
on trusted local builds. Run `python3 verify-lite.py ROOT` on a root extracted
with ownership preserved to check the separate private standalone launchers.
This also checks the wrapper's supervisor hash in addition to both SDL pins.

See [Saturn readback experiment](saturn/README.md) for the native-resolution path.

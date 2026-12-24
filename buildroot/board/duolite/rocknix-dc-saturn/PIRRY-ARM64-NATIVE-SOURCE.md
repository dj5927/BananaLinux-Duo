# Saturn standalone: native AArch64 Pirry + adapted RG DS fixes

Not an installed engine or firmware candidate. No Saturn registry route is
admitted, no default engine changed. No ARMHF compatibility assumed. The
user wants ROCKNIX standalone Saturn, not a renamed Yabadabadoo libretro
core.

## Exact source and architecture

* Official ROCKNIX next pin 26aa6ba077cbb165e1d03605128f35fbf6751c48
  `projects/ROCKNIX/packages/emulators/standalone/yabasanshiro-pirry-sa/package.mk`,
  Git blob 54d3b7e0e1245a82248d68461909f692c7494119, GPL-2.0-or-later.
* Yaba Sanshiro Pirry v1.6.4 pin
  4b7b7721ad9de6039281390762372f364a1f30a6 (same as our RG DS
  `tools/saturn-pirry/build-arm64.sh`). GitHub source archive SHA256
  a63c3e4a9dd76fabb84911fce0332a3940d8089db893b7ebc6e02cc5c2b34095.
  This archive contains unrelated prebuilt platform DLLs and Vulkan libs;
  selectively extract only reviewed source for this proof, never package
  those binaries. No BIOS/ROM used.
* The exact SA CMake path YAB_PORTS=retro_arena, USE_EGL=ON,
  USE_OPENGL=OFF, YAB_WANT_VULKAN=OFF, YAB_WANT_DYNAREC_DEVMIYAX=ON
  selects `sh2_dynarec_devmiyax/dynalib_arm64.s` when
  CMAKE_SYSTEM_PROCESSOR=aarch64. Actual native AArch64 object compiled.
  The donor recipe's generic x86_64 processor argument must not be
  copied for ARM64. The separate legacy SH2_DYNAREC setting is not the
  native devMiyax route. No Mali driver or ARMHF loader.
* Existing RG DS Pirry native adapter applied zero fuzz. Then apply
  `pirry-lite-rgds-semantics.patch` only for this isolated Lite build.
  Do not apply these hunks to a different engine or update RG DS.

## Adapted RG DS semantics

1. VDP2 CRAM mode 0: both physical banks mirror in either direction;
   compare each bank independently even when the addressed value is already
   unchanged. Long writes crossing bank or end of CRAM preserve SH2 word
   order and wrap. Notify actual Pirry renderer callback after each changed
   physical store. Mode 1 independent, mode 2 full aligned 32-bit colour
   callback (both entries when crossing).
2. DSP: Pirry uses a differently clocked, native sample pipeline, so do
   not transplant the RG DS libretro mixer/SCSP state chunk. Implement
   the same RG DS policy on actual Pirry: default disabled in both the
   SA config and menu, require enabled AND nonempty program, latch live
   atomic toggle once per sample, clear stale EFREG and allow existing
   dry path for DSP-only slots while inactive. Byte MPRO writes previously
   failed to invalidate the active-program length (word writes already did);
   fix and rebuild from actual restored program after state load.
   Correct two actual GCC14-incompatible sound worker callbacks.
3. VDP1: RG DS fix was explicitly **software renderer** front/back buffers.
   Adapt its optional V1FB tail to this SA's FILE-based YSS stream, before
   existing movie offset; old tails remain readable. Obtain actual Pirry
   soft front/back after the native worker drains, validate complete
   extension into temporary RAM before copying, preserve file position.
   Malformed tail reports incomplete state only after normal unmute/reset,
   never silently copies a partial framebuffer. Fix existing soft
   renderer's five mistaken calls passing palette pointer to GL alpha
   API and actual worker ABI prototypes. The default standalone renderer
   is VIDCORE_OGL; its actual GPU textures are different from these
   software buffers. **GPU VDP1 restoration has not been ported or
   validated.** Do not promise the soft-tail fix repairs the default SA
   GPU path. Real current GL context, draw/read buffer synchronization,
   safe readback/re-upload and physical cold save/load test are required.

No cross-engine savestate compatibility or solved gameplay/audio claims.
No forced DSP on or forced lower resolution.

## Actual evidence

Reproduce with `test-pirry-native-source.sh` and the verified source
archive, fresh scratch, Bootlin 2025.08-1 GCC14.3 AArch64, qemu-aarch64,
Khronos GLES headers from exact Mesa 26.3.1 source. The script extracts
only required pinned text source, applies common and candidate patches
without fuzz, cross-compiles actual translation units and runs fixtures
linked to actual code (no ROMs, no GPU). All passed twice including from
fresh selective extraction:

| Unit | AArch64 object SHA256 |
|---|---|
| native dynalib_arm64.s | d59ab92a6c35a9463df8086a57e74c5f9e6d08b9fb987c9e6bbb1858e318126c |
| vdp2.cpp | 491ebfa024bb16145af4f75a678d45e9e4d3217270c91543049ec33a7b49b742 |
| scsp.c | 56abc320f7b28d63e77c7f5f203ce3df7f162cfacc70f44dffb6747f1579165d |
| scspdsp.c | e73fa0faefcc30e19252fa56879262daf3064d48f518cfde99886778865e7a81 |
| memory.c | da74055d7a267206a318940db1a9430b70219c3cb74dedcad2fe7b25f0be17de |
| vidsoft.c | 97fb05aad11b7b8e8543fd3b8f26a2c0c33389d73a760cb71114aa86d060ac13 |

QEMU Cortex-A72 real VDP2 functions, test renderer callback + RAM:
same-value lower repair, upper-to-lower mode0 mirror, boundary/wrap,
separate mode1/mode2. Real SCSP toggle API + actual DSP sample function
runs synthetic microinstruction writing EFREG=0x1234, detects empty/off
and last step 127 (128 steps). Actual soft front/back accessor and
optional V1FB tail restores two distinct synthetic buffers, legacy no
tail unchanged, malformed recognized tail unchanged; no full YSS game
state or default OGL claim. Stock Saturn launch fixture four tests pass,
new synthetic existing Pirry backup guard passes. These are not a
complete linked standalone binary, audio waveform, GPU context or
physical device. The observed unrelated upstream memory.c warning about
16-bit read returning 0xffffffff is unchanged.

## Save and owner contract

The exact same Pirry pin enables extended backup in SA and defines
8MiB backup RAM (bios.c tweak_backup_file_size). It checks four copies
of the 32-byte interleaved BackUpRam Format header before its own
format/extend; the Lite launcher must reject anything else before
boot, not silently reformat or extend a prior 64KiB or unknown file.
Existing canonical `/data/saves/saturn/backup.bin` of exact 8MiB
Pirry format stays in place; no copy, move or overwrite by this preflight.
Separate `/data/states/saturn/pirry-lite` engine/board snapshots,
never consume old RGDS or Yabadabadoo states. Yabadabadoo's other
raw/per-game files remain untouched and not claimed compatible.

Current source gate refuses unqualified Lite launch before supervisor
side effects, requires immutable exact independent package/SDL owner
receipts (not produced by this patch), existing top lease and control
FIFO, exact touch IDs and the existing read-only BananaFront top lease
probe. The intended native Adreno path must use a separately qualified
patched SDL2 KMSDRM library in the dedicated private runtime, exact
`libEGL.so.1` / `libGLESv2.so.2`, ALSA, never Mali or full-card/master
fallback; original RGDS software and supervisor paths untouched.
Use existing RGDS supervisor/QuickBridge and BananaOS lower control
menu path; do not introduce another lower-panel renderer. Positive
physical proof of rotated 1080x1920 upper vs 1920x1080 logical image,
actual lower touch and per-game controller mapping, native F menu,
save/load, sound and deep sleep/return still required. Do not reuse
EasyRPG software dummy SDL route for a GPU renderer.

## Remaining standalone package build before private admission

Current source CMake uses ExternalProject network downloads. It must be
rewritten to offline-only, with source/hash/license verification:
Eigen gitlink c34a9130bc585b288703bd9716d7efae194974e2;
JSON v3.2.0 exact commit 359f98d14065bf4e53eeb274f5987fd08f16e5bf;
devmiyax/libchdr 074ff1614f2a685f2b5a95b0e788bff6297d5680;
zlib 50893291621658f355bc5b4d450a8d06a563053d; libpng 1.6.37.
ROCKNIX uses SDL2, boost, openal-soft, zlib, EGL/GLES and host-built
m68kmake/bin2c; use pinned Buildroot system dependencies only after API
comparison; no auto-fetch at configure/install/run. Source CMake can
select genuine AArch64 devMiyax and old scsp.c (YAB_USE_SCSP2=OFF; its
native yinit.use_new_scsp uses its internal pipeline). Native SDL2
lease/portrait layer, exact controller DB + raw input IDs, EGL/GBM and
ALSA, full compiled and included source license/asset inventory, actual
linked ELF dependencies, root slot capacity and physical acceptance
are not yet complete. No candidate Kconfig/registry activation or
firmware. Do not allow an ARMHF core in ARM64 store as an alternate.

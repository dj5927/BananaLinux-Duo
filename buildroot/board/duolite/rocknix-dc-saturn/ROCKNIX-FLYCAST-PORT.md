# Source-only Dreamcast admission assessment

Recommendation: qualify ROCKNIX's Flycast 2021 RetroArch core first on Duo
Lite. It is the shortest path to a playable candidate, not a finding about
actual FPS. Modern Flycast LR is the second controlled comparison;
standalone Flycast is a separate native owner-port project. Duo/Duo Lite
Plus SM7750 remain gated behind qualified display and audio owner support.

Source snapshot:
[ROCKNIX next 26aa6ba077cbb165e1d03605128f35fbf6751c48](https://github.com/ROCKNIX/distribution/tree/26aa6ba077cbb165e1d03605128f35fbf6751c48),
tree ccdbe0e245ae88ed5ff0b4f3ce51c38f583c637f.
The exact SM6115 supported-emulator document lists flycast2021 as default,
modern flycast LR and flycast-sa as alternatives, with cdi/gdi/chd/m3u/cue.
No claim of shipped Banana binaries on this basis.

| Recipe | Verified upstream pin | Recipe SHA (Git blob) |
|---|---|---|
| libretro/flycast2021-lr | metallic77/flycast 603814c9f73b773c455d9a497f389d2f93a257fd | 3b7e8dcaad328c2d1211e7684b526434c165257a |
| libretro/flycast-lr | flyinghead/flycast 7adbf3caef251b153e348df3f469a0f35878339d | ad19799e74144a52f4d1714cdf5b51e638f31fe4 |
| standalone/flycast-sa | flyinghead/flycast 5aa091fde632fb332c8d8c34e280d62dc951954c (v2.7) | 4a0829507d8ed505537b87b74742113c5f9d5ae3 |

All upstream GPL license texts must be preserved; neither recipe is stated
non-commercial by ROCKNIX. Top-level GPLv2-or-later does not settle all
vendored code. Old fork's xBRZ is GPLv3 with exception specific to MAME
(not Flycast); its PicoTCP COPYING permits GPLv2 or GPLv3 and libchdr has
BSD-style notice. glslang contains mixed permissive/NVIDIA notices. Verify
the actual compilation inventory and GPL compatibility, including xBRZ
and any GPL2-only or NC files, before a public redistribution. The
modern Git pins require exact nested gitlinks and dependency notice
inventory. Do not infer grant from the fact ROCKNIX ships a binary. No
firmware, BIOS, games, keys or saves acquired or bundled. No build made.

## First trial package design (not installed or enabled)

Use exact flycast2021 tarball from
https://github.com/metallic77/flycast/archive/603814c9f73b773c455d9a497f389d2f93a257fd.tar.gz
with donor's SHA256 8aa94bdd669bab05a10ff03c8a977eccd41a30063271da3f81a7a50b1a72f4ca.
Verify fetched bytes before unpacking; no prebuilt binary. The two direct
source fixes in donor package are GCC14 libzip missing unistd include
(blob 6b5bf785ae623b0a177027f8b395a27ce3057372) and disabled GLES postprocess
(blob de7a05eb12862b7b1c632eb59c0d77aaef77bd81). Port those exact hunks
under review (second changes a rendering feature; compare visual output).
Donor AArch64 patch 8afa29d92a390b68ca56c2ce5b24d51d3f5bf69a
uses @DEVICE@ substitution, preserves env flags and sets ARM64 dynarec,
LOW_END/LOW_RES; applies -Ofast, -fno-stack-protector, LTO. Do not blindly
copy the hardening reduction, distro substitution or A55 tuning.
Prefer upstream actual generic arm64 block with reviewed toolchain flag
preservation, TARGET_LINUX_ARMv8, native AArch64 dynarec, GCC14 fixes,
FORCE_GLES=1 HAVE_VULKAN=0 HAVE_OPENMP=0 HAVE_LTCG=0 and native
Buildroot C/C++/linker env flags. Preserve compiler hardening and avoid
unqualified microarchitecture extensions. Match donor's unique
CORE_OPTION_NAME flycast2021 (otherwise collisions with modern flycast).
Require complete target-only link and notices before any package
registration; install only flycast2021_libretro.so and exact metadata
under the existing shared target-core convention.

Why GLES first: Lite alpha6 RetroArch v1.22.2 configure explicitly
disables Vulkan, X11, Wayland and SDL audio and enables KMS/EGL/GLES2/3
and ALSA. Its Mesa package uses Freedreno/Turnip, but installed Vulkan
does not imply RA Vulkan rendering. GLES libretro requests frontend
hardware context; no standalone DRM open/lease, SDL input daemon or
additional compositor. The old core advertises hardware contexts and
requires full paths. Real physical GLES context/reset and owner handoff
still require verification. Modern Flycast CMake LR should use
LIBRETRO=ON, USE_OPENGL=ON with USE_GLES=ON, USE_VULKAN=OFF initially,
WITH_SYSTEM_ZLIB=ON, native libzip, reviewed OpenMP and source submodules.
Only after separate Vulkan frontend qualification compare Vulkan against
GLES; do not globally enable RA Vulkan for existing cores.

First admission must be opt-in Lite-only package candidate with exact
source hash and all dependency notices, ELF64 AArch64 shared lib,
no host/Mali dependencies or RPATH, exact retro exports, QEMU safe
retro_get_system_info/retro_init/retro_deinit fixtures; QEMU is not
a renderer/game test. Add one existing RetroArch Dreamcast route only
after package identity and physical trial. Keep current withheld
registry and current eight active unchanged today. Do not put the core
in BananaFront until actual hardware-context support is independently
proven. Real compressed root payload + >=16 MiB headroom on existing
1GiB A/B slots, not merely raw file size.

## Data, display and acceptance

Upstream core reads system directory, appends dc/, and gets frontend
save directory (fallback to system/dc). It supports per-content VMUs.
Reject launch if appropriate existing private save and BIOS paths
cannot be routed distinctly; never silently redirect into ROM folder.
Use a separate Flycast2021 test save profile, no symlink, no automatic
migration or overwrite of existing EasyCast, modern Flycast or native
VMUs/flash/save states. Verify user-owned dc_boot.bin and dc_flash.bin
lookup or documented lawful HLE mode; no BIOS distributed. Exercise
reload VMU save on same game and distinct same basename across cards.
Do not promise cross-build state compatibility.

Banana existing RA menu/F/pause/HUD/controller route is the starting
point. Real two-panel lease, F/native A/B/analog D-pad and triggers,
native per-game settings, sleep/wake, exit restored owner frame and
no unrelated display ownership change are acceptance gates. Core can
render VMU overlay on same upper game image; separate lower VMU/touch
is not included, needs Banana-owned VMU pixel tee/bridge like earlier
EasyCast source. Apply only if qualified, not copy an independent full
screen SA GUI. Test on private real logs of owner-supplied cdi/gdi/chd/
m3u/cue, title/exit/crash/relaunch, audio and frame pacing/60-Hz native
resolution without cheats or lowering resolution to obscure performance.

Current EasyCast 0.3.3 source b6ae933549ea1b6d91a37a828fe60f971552a838,
matching GPL archive SHA 290194a5c07080b0c96b101b475ab784a2c816af8a51381142ad9b54fb2e24ee
and legacy native RGDS runtime is Mali-dependent. Standalone official
ROCKNIX v2.7 does not require that proprietary Mali stack, but its
native SDL2/ALSA/libzip/curl/miniupnpc/lua54/libao package and preferred
Pulse backend config do not replace Banana owner architecture. Its
SM6115 config expects 1920x1080 fullscreen; startup script actively
moves saves and uses symlink, gptokeyb, system-wide kill, EmulationStation
settings and /storage layout. Do not import. Standalone port requires
native lease-only backend, no master/card reopening, rotation/scale,
ALSA, controller profiles, per-game config, menu/HUD and lower VMU
pixel path with exact teardown. No real FPS comparison currently.

SM7750 must not assume Lite DRM, Touch, firmware or input maps. Reuse
only portable ARM64 sources and private package-level tests, then wait
for actual per-model owner/qualified GPU/audio/controller readiness.

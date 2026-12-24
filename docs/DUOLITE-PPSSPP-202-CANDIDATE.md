# PPSSPP 2.0.2 package-only candidate (not enabled)

The official v2.0.2 release was published December 22.
[Release](https://github.com/hrydgard/ppsspp/releases/tag/v2.0.2).
Annotated tag 8e9e3b9e115babeddb95f9d4217d590205d1dfd2 peels to commit
facf1f401c5fe1cf56c66463352c80ec1f2f7419, tree
0ae59120445f953885c0a6c52cd37bbef6ead670.
Official ROCKNIX next 26aa6ba077cbb165e1d03605128f35fbf6751c48 provides the
recipe reference, not the version: there LR is 1.20.4 and SA 2.0.1.
The requested v2.0.2 itself still has an actual libretro CMake target
(ppsspp_libretro.so), no desktop SDL3 dependency for LIBRETRO=ON, and
continues to use RA's system/save-directory protocol.

- New Kconfig is opt-in, exact Duo Lite board gate, AArch64,
  threads/C++/dynamic/EGL/GLES, selects source-built FFmpeg 6.1.5
  (libswscale), zlib, libzip, zstd, libpng and freetype.
  Buildroot olddefconfig tests passed on stock Lite (off), opt-in Lite
  (on, dependency closure resolved, FFmpeg nonfree off), and RG DS
  (attempted on but removed). No active defconfig changes.
- Source recipe cross-builds the exact upstream gitlinks. The old ROCKNIX
  1.20.4 FFmpeg branch used a precompiled submodule layout; this source
  uses the genuine system FFmpeg instead, avoiding any imported binary.
  v2.0.2 upstream can also build bundled FFmpeg from source, which is a
  future alternative if FFmpeg ABI qualification fails. The tiny CMake
  patch honors explicit VULKAN=OFF (upstream otherwise sets ON on Unix)
  and applied with no fuzz to the exact CMake source. First graphics
  route is GLES/libretro on existing RA KMS/GL, not Vulkan direct.
- No package was compiled: system FFmpeg API/ARM linker/required
  submodule closure remain actual build gates, not inferred successes.
  Buildroot package-only goals may build in isolation after disk/toolchain
  review; no prebuilt ARM ELF is substituted. Unused Apple SDK gitlinks
  and source test materials are not installed, and the exact full
  corresponding GPL source bundle with build scripts/patches and all
  submodule/dependency notices must be verified before any publication.
- The package-only install path places the candidate core and exact
  upstream text compat.ini under the immutable PPSSPP package directory.
  It does not seed data card assets. The actual upstream core expects
  RA system_directory/PPSSPP/compat.ini and VFS assets. It requests the
  RA save directory as memStickDirectory. Finish official asset license
  inventory, immutable staged layout/only missing copy, region and font
  support, separate save state locations, and compatible raw SAVEDATA
  profile before admission. No original Sony firmware/BIOS, guest ROM,
  proprietary font, broad assets copy or automatic download/migration.
- Lite existing registry run-easyemu PSP remains withheld. The production
  qualifier now explicitly refuses PSP even if a package-only ELF exists
  or a common/stale row points to PPSSPP RA. Actual stage/merge fixture
  passes, including that refusal and unchanged valid groups/custom card.
  A later explicit qualification patch may route PSP to run-retroarch
  ppsspp %ROM% using the existing top-only inherited owner. The existing
  BananaFront whitelist excludes PPSSPP. No changes to RA/SA runtime,
  menus, controllers, saves, user data or old EasyPSP variants today.
- Native v2.0.2 still requires SDL3 and SDL3_ttf on the non-libretro
  desktop route. Do not activate a native build without actual SDL3
  inherited DSI-1 270-degree lease, DP-1 preservation, touch isolation,
  correct pad mapping, audio reset and quick menu/exit/relaunch. Do not
  install donor service/TTY scripts, /storage hardcoded saves, DRM master
  or suspend ownership. SM7750 Duo and Plus use the same portable core
  source only after their separate Armada owner and display/input
  qualification; no SM6115 binary or board profile imports.
- Lite A/B root slots are 1 GiB each. Actual older alpha3 root SquashFS was
  143,495,168 bytes; no claim about latest remaining capacity. Measure
  stripped final core+dependency+assets and final sealed root sizes before
  any image/OTA. Preserve both 1 GiB roots and external SD geometry.

Strong later acceptance: actual native AArch64 package build, ABI/DT_NEEDED,
ROM-free libretro identity, real DSI-1 rotated GLES pattern under top lease,
DP-1/menu/input/audio handoff, clean quit/crash and relaunch, actual
user-provided licensed-game tests and raw saves with states isolated.
No package activation, no device, no firmware build, no release.

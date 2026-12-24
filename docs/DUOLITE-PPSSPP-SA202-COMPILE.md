# Duo Lite PPSSPP 2.0.2 native compile qualification (not runtime)

Official annotated tag v2.0.2: 8e9e3b9e115babeddb95f9d4217d590205d1dfd2;
peeled commit facf1f401c5fe1cf56c66463352c80ec1f2f7419, tree
0ae59120445f953885c0a6c52cd37bbef6ead670. ROCKNIX next
26aa6ba077cbb165e1d03605128f35fbf6751c48 is a dependency/platform
reference only (its standalone recipe is 2.0.1, not 2.0.2).
No external game assets, third-party cheat DB or prebuilt executable copied.
The verified SDL release archives are SDL3 3.4.10 and SDL3_ttf 3.2.2,
both Zlib licenses with standalone package hashes.

Buildroot 2026.02.3 has SDL2 but not this SDL3 / SDL3_ttf package pair.
Select the optional Lite-only compile qualification symbol in an isolated
output directory. Build SDL3 and TTF to staging, and PPSSPPSDL to its
package build directory. Do not install target binary, SDL3 libs, assets,
desktop icon, registry row or launcher. Existing default and RGDS configs
are unchanged. This qualification also leaves the independent libretro
PPSSPP candidate unchanged. Both candidates must stay disabled in ordinary
images until actual validation. The SDL3 CMake postconfigure hook rejects
missing KMSDRM/GLES2/ALSA rather than silently accepting a different backend.
The standalone PPSSPP source must still pass real AArch64 CMake/link against
system FFmpeg etc.; git submodules are pinned but legally reviewed before
any source/binary distribution.

## Why the normal ROCKNIX launch path is not safe here

SDL3 3.4.10 source `src/video/kmsdrm/SDL_kmsdrmvideo.c`:
`get_driindex` probes master; `KMSDRM_Available` and
`KMSDRM_InitDisplays` open /dev/dri/card*; `KMSDRM_GBMInit` reopens card
and calls drmSetMaster; AcquireVT/ReleaseVT change master; VideoQuit may
restore the CRTC. This is not the inherited upper DRM lease. The current
Lite launcher must retain lower ownership throughout. The separate next
revision must validate the inherited lease objects, duplicate the exact fd,
skip master/card discovery and VT coupling, bind GLES/GBM only to the upper
connector, restore only leased CRTC, and reject every wrong/unavailable lease.
The SDL3 panel-orientation property does not prove a transformed render.
Duo Lite needs explicit tested 270-degree composition for both game and native
UI/text, not merely window dimensions. No Vulkan `VK_KHR_display`, DRM master
fallback, RGDS Mali binary, or unqualified Turnip assumption; Vulkan requires
a separate lease-capable WSI admission and actual physical proof.
ROCKNIX uses GLES2/FBDEV path as a build reference; the candidate disables
Vulkan at CMake (upstream otherwise forcibly sets it on Unix). No production
launcher inherits ROCKNIX's unconditional kill -9.

## Runtime admission prerequisites

* AArch64 compile/link, source/license and required asset manifest (fonts,
  keyboard maps, flash0 and compatibility files) with no runtime downloads.
* Owned top lease, actual rotated native settings and PSP gameplay, lower
  BananaUI retained, touch/pad input exclusive, global Nintendo mapping.
* Native PPSSPP `UI/NativeApp.cpp` establishes `--memstick` before loading
  config and creates system directories there. Use isolated candidate
  memory stick on verified writable SD (not current HOME or RGDS config).
  Tests must check exact `PSP/SAVEDATA`, `PSP/PPSSPP_STATE` and config paths.
  Never blindly copy/move old libretro saves or states. Design explicit
  compatible in-game saves after two-way test; savestates remain isolated.
* Existing Banana audio release receipt before SDL ALSA opens; verify
  actual SDL audio close and game exit before menu audio resumes. No forced
  tear-down or save loss. No background audio mixer or unsafe ALSA route.
* QH-style lower menu, idempotent F/menu request and native option capability,
  pause/save/load/exit acknowledgement; no hidden duplicate menu or forced
  kill. Existing PPSSPPUI standalone doesn't natively implement our Banana
  lower protocol. Never claim it does.
* Actual cold launch, repeated launch, exit, game/save/load, speaker and
  headphones, suspend/resume and owner lease failures on the real Lite.

Current tested evidence: exact official SDL archive and license SHA-256s;
actual Buildroot 2026.02.3 default Lite, opt-in Lite and RGDS olddefconfig;
only opt-in Lite selects all three candidate symbols. Buildroot's real
show-depends resolved libdrm/GBM/EGL/GLES/ALSA/libudev-zero and SDL3/TTF/
FFmpeg etc. No full source compile, target link, actual KMS SDL3 execution,
gameplay or physical audio/rotation proof in this revision.

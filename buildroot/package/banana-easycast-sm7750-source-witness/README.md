# SM7750 Duo / Duo Lite Plus native EasyCast source-only witness

Separate from the Flycast 2021 libretro core and from the Lite private native
runtime. This source preparation admits **no build, runtime, physical model,
public redistribution, root image or OTA**. It uses the exact existing
owner-local EasyCast 0.3.3 GPL source archive, upstream commit
b6ae933549ea1b6d91a37a828fe60f971552a838, SHA256
290194a5c07080b0c96b101b475ab784a2c816af8a51381142ad9b54fb2e24ee,
and exact reviewed preparation source from commit
c825458f69a1b3080c7ed9837884bb3c3880ee61. No donor ELF, binary resources,
BIOS, flash, game, music/media, no download. The 5218 exact positive text
sources exclude embedded art/EEPROM/templates, lower generic panel code,
unreviewed resource embedding. The source replay before CMake generation
has exact tree SHA e3f40d8ddaa095a6cc7ec58006c414956e313052a3f5f56a3e1c6ea52c877b4e.
It is separate from the later generated Lite source version byte.
The SM-only transform replaces the entire Lite accepting main guard with a
compile-link witness early denial (volatile compile-only flag, return69
before initialization); no Lite owner markers/path, network/game or
device action is accepted by this witness. New exact source tree SHA
15429e804178bcac418c0f0f87efd761d80f588420db493200cc6d48eb62a29c.

Run only in a new private networkless non-root scratch, using local exact
GPL source archive and exact local A53 SDL2 2.32.10 source archive (not Lite
ELF or private SDL2 runtime). The script rechecks every preparation file,
actual text tree and source-only transform. It collects available upstream
notices with the actual stock A53 SDL2 license. Independent chdpsr/md5/
miniupnpc notices remain unresolved; private local source witness only.
No public binary redistribution. Keep original corresponding source.

Future separately admitted compile uses the exact SM7750 Cortex-A53 SDK
from the independently reviewed full source/legal graph, NOT the Lite
Cortex-A73 SDK. Native target `flycast`, `LIBRETRO=OFF`, pinned
`SOURCE_DATE_EPOCH=1798175902`, `USE_GLES=ON`, `USE_GLES2=OFF`,
`USE_VULKAN=OFF`, `USE_OPENGL=ON`, `USE_HOST_SDL=ON`,
`USE_HOST_LIBZIP=ON`, `USE_ALSA=ON`, `USE_LIBAO=OFF`,
`USE_PULSEAUDIO=OFF`, `USE_OPENMP=OFF`, `USE_BREAKPAD=OFF`,
`USE_LUA=OFF`, `USE_DISCORD=OFF`. Actual A53 SDL2/EGL/GLES/ALSA/curl/
libzip provider ABI and exact source/notice/compile permits must pass first.
This script deliberately does not invoke CMake or a compiler.

For a future real supervised device runtime, use the verified shared SM
PID1/FDT model identity and actual inherited top-only DSI-1
1080x1920-native/270-degree-rotated lease, logical 1920x1080,
independent DSI-2 1280x960 owner and separate engine-specific present/exit
acknowledgements. No generic RGDS, Lite DP-1, or full DRM card master.
Duo top focaltech i2c8 60/120Hz; Duo Lite Plus top Himax i2c8 only 60Hz;
both lower focaltech i2c6. Correct selected DeviceModel/FDT is not alone
physical identity. Reuse no Lite private SDL2 binary. Exact new private
A53 driver/lease/input/audio/save/return-to-menu qualification is required.
No protected ROM or BIOS is part of this source witness. User-local
Dreamcast media and real BIOS/flash would be separate later owner-provided
runtime inputs, never downloaded or synthesized.

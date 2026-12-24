# ARMSX2 source-only qualification (not a firmware feature)

Exact upstream ARMSX2/ARMSX2 commit `28dba6071d25398032d830eda9ce3f675ac0e645`,
tree `2672bce11ec0cd4e8c601c64848c3d04883b43d6`. This is an additional
compile-only package candidate, **not** a runtime, production rootfs or OTA
allowlist. No public workflow may build it until the independent selected
source graph, complete dependency notices and rights scope are reviewed.

## Exact filtered source

`source-plan.json` selects 2743 regular text/source paths (2738 unique Git
blobs). It retains the original 2684 source/document/shader text paths plus
exactly 59 DXBC translator files under
`platforms/android/app/src/main/cpp/3rdparty/dxbc/`; no other Android tree.
The translator is marked as modified DXVK/PancakeTAS (78ab59a8) zlib/libpng
source in its CMake and LICENSE. FrameGen's Eden/lsfg-vk copyright and GPL
source notices remain intact. The plan excludes raster assets, example
SVG/font, WinPix DLL/LIB, audio/video, BIOS, game content, resource archives,
and all unselected paths. No Lossless.dll or its translated shaders are
included.

Run in an isolated source-only environment with an empty Git object cache:

    mkdir -p /path/to/source/buildroot/package/banana-armsx2/source-cache
    python3 tools/duolite/armsx2-source/prepare-source.py /path/to/source/buildroot/package/banana-armsx2/source-cache

The fetch initially requests commit/tree metadata only (`blob:none`) and
requires no blobs present, then positively requests only the selected Git blob
IDs. It verifies the exact tree, allowed object set, path/mode/SHA-1, text
encoding and binary/media magic. The deterministic USTAR uses fixed uid/gid,
source commit timestamp, sorted paths and no compression (avoids cross-host
zlib differences). Expected 70,041,600 bytes, SHA256
`7be22824119ebe7509bb3ccbc6bb0545e7b10fba7d192331f488d8d71a195fd3`.
Never publish the generated source cache automatically, and never replace
the filtered archive with an upstream full repo tarball. The Buildroot source
stage must use exact local file transport with both fallback mirrors disabled.

A source/legal witness can then run the named package `*-source` and
`*-legal-info` targets; no package compile, target install or image.
ARMSX2 declares 34 individual notice paths with SHA256, including the DXBC
license SHA256 `a5cb1a6ded7d2d7e92d550ba28edd21be2d1d4044662b399887351023e30ce64`.
Shaderc 2025.4 uses the exact four upstream source archives with pinned
notices and the upstream ARMSX2 static patch. Only the static
`libshaderc_combined.a` and headers stage into the matching SDK; no shaderc
target installation. The later full legal witness must include all selected
dependency source/notices and separately account for Bootlin and each
bundled license. This is not a blanket redistribution review.

## Compile-only and LSFG boundaries

Native standalone SDL3 only, Vulkan and GLES renderer code, Qt and libretro
OFF, X11/Wayland API OFF, no embedded resources/patches, no bundled emoji
font and no runtime resource copy. Shared staging SDL3 Vulkan is enabled
only by this mutually exclusive opt-in ARMSX2 package; PPSSPP remains
Vulkan OFF. No package install or app/ROM folder is enabled. The source-only
main guard refuses all normal invocations before heavyweight init;
`--help`/`--version` are pre-init only. A volatile false guard preserves the
real linked emulator references instead of optimizing them out.

The exact LSFG native FrameGen code and DXBC translator are built via
`ARMSX2_ENABLE_LSFG=ON` and the target-specific
`PCSX2_FLAGS INTERFACE ARMSX2_HAS_LSFG=1`. No proprietary DLL is fetched or
bundled. The upstream per-game setting `LsfgEnabled=false` and empty DLL path
remain unchanged. Linux capability explicitly remains false, because the
upstream hardware selector is Android-only. This is a second independent
runtime denial: a successful link is **not** a native PS2 or LSFG demo.

A future measured device-specific native renderer qualification needs exact
Vulkan physical GPU/driver identity and required features, upper-panel
lease/display geometry and return/handoff (never global DRM master or a
global Vulkan layer), suspend/exit cleanup, audio and independent lower
UI. Adreno 6xx is permitted by upstream only with Turnip; do not infer Lite
support. Duo/Plus need separate physical tests despite similar hardware.
Keep the optional user-owned Lossless.dll on SD (e.g. a locally chosen
`/data/lsfg/Lossless.dll`); never distribute it, derived shaders or caches
through firmware, OTA or diagnostic uploads. Upstream LSFG4 needs 3.3+,
LSFG3.1 otherwise; the Vulkan GPU, DLL validity, init failure and device-lost
gates remain. Distinguish real emulation FPS/speed from generated display FPS
and demonstrate actual frame pacing/latency at each panel's refresh rate,
with safe fallback to normal presentations on missing DLL, unsupported GPU,
resource failure, or generated-frame overhead. No unsupported native claim.

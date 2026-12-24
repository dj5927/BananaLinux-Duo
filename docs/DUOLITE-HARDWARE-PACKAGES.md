# Duo Lite hardware package bring-up (RG DS .41 base)

Base: dj5927/BananaLinux `c7fbeb2a728c99e79fb744cd1265351296e4b0c4`.
Donor: dj5927/bananaos_duo `75082d42dae3904f8335be9c1d5361359cce4e85`,
`overlay/buildroot/package/` and
`patches/0001-duolite-rebase-rgds-0.8.0.38.patch`. Only these hardware
package definitions were imported, not donor emulators, prebuilt target
libraries, images, assets or boot firmware. Existing RG DS/Plus package
choices remain unchanged.

| Recipe | Pinned upstream | License or firmware evidence |
| --- | --- | --- |
| Mesa Freedreno/Turnip | Mesa 26.3.1, MSM KMD | MIT, SGI and Khronos; license files listed by recipe |
| Adreno SQE firmware | linux-firmware 20251011, `qcom/a630_sqe.fw` | Pinned firmware, LICENSE.qcom and NOTICE.txt hashes; notices installed next to other target licenses |
| QRTR, rmtfs, tqftpserv | linux-msm versions 1.2, 1.1.1, 1.2 | BSD-3-Clause source package and license |
| ALSA UCM | ALSA UCM 1.2.16.1 plus the Duo board's UCM profile | BSD-3-Clause pinned archive and upstream license; board attribution lives with the board overlay |
| SFTP subsystem | OpenSSH portable 10.2p1 | OpenSSH LICENCE; only sftp-server is installed; existing Dropbear authentication and UI switch still govern access |
| Duo radio/audio/GPU support firmware | ROCKNIX/extra-firmware `925dfb5efbe5d6c3ca654f81e3e1f367f8492777` | Reuse the existing source archive SHA256; exact Git tree confirms selected paths. No redistribution grant for these SM6115/SM6125 blobs was identified at the pin, so Duo legal-info excludes redistribution of this source archive. This is **not** a grant to publish built images containing the blobs. Verify rights for each component before public distribution. |

The firmware recipe now installs only the Duo-specific WCN3990 board and
firmware pair, Bluetooth firmware plus its Retroid NVM, and the SM6125 DSP,
GPU and speaker support paths. No generic NVM alternative, Mangmi files,
RK3566 amplifier firmware or unrelated SoC payloads are installed on Duo.

## Configuration contract

Top-level wiring (separate from these recipes) must select `BR2_BANANA_DUOLITE`,
Cortex-A73 and real udev via eudev. Make package hardware choices explicit.
Use Adreno only; do not select Panfrost/Mali or Realtek Bluetooth for this image.
RetroArch uses real udev and SDL2 on Duo; RG DS/Plus still use their existing
libudev-zero and no SDL2 for RetroArch. The existing user-facing Dropbear
switch stays off until deliberately enabled.

RG DS's explicit A55 flags remain on its own scripts. BananaDS, BananaFront,
NanoDS, DSCore, DOSBox Pure, BananaNES, Genesis Plus GX, Mesen and Nestopia
now use the selected A73/ARMv8.0 baseline or target compiler on Duo. Known
RG DS profile training is suppressed on Duo. Shared source packages such as
Snes9x, PicoDrive, FCEUmm, Gambatte, mGBA, gPSP, FBNeo, Beetle, PCSX Rearmed
and Mupen64Plus-next use the toolchain ISA in their recipe; this checks recipe
scope, not every upstream inline intrinsic, game, shader or runtime. Do not
substitute an RG DS A55 compiled core hash for a fresh A73 build.

Do not select unqualified DraStic, SuperDrastic, Peel3DS, or Pocket Native
binaries on this profile. Store/MAME packages do not default on; when the Store
is deliberately selected later, omit its RG DS-only offline GBADS payload.
Existing GD/DS and GBADS packages are not changed on RG DS. Preserve all source
and registry code for later qualification.

## SDL2 (separate patch commit)

Use SDL2 2.32.10 with existing patches 0001/0002 intact. For Duo only, the
external make layer passes `CPPFLAGS="$(TARGET_CPPFLAGS) -DSDL_BANANA_DUOLITE=1"`
through SDL2 configure options. Then dummy/offscreen video can render through
the inherited `BANANA_DRM_LEASE_FD` when `SDL_BANANA_PANELS=top` and
`SDL_BANANA_TOP=DSI-1`. Validate a single 1080x1920 connector/CRTC and the
top plane(s), use 270-degree software rotation and keep lower owned by BananaUI.
Use exact donor `BANANA_TOUCH_TOP=4a88000.i2c` to opt in to top touch.
The plain SDL KMSDRM backend is not made lease-safe by these patches.

Duo ALSA enables nonblocking playback, a short refill wait and two-period
startup prefill while keeping the third hardware period available. RG DS
keeps SDL's unmodified ALSA defaults. This is **not** proof that physical
resume latency, Wi-Fi, display handoff, touch or audio is fixed.

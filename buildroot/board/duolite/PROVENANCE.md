# Retroid Pocket Duo Lite board donor

Userspace base: [RG DS v0.8.0.41](https://github.com/dj5927/BananaLinux/tree/c7fbeb2a728c99e79fb744cd1265351296e4b0c4).
Historical board donor: [Duo Lite Alpha.5](https://github.com/dj5927/bananaos_duo/tree/75082d42dae3904f8335be9c1d5361359cce4e85). The RG DS launcher, apps and build layout are the basis of this new port; the old Duo fork is not the application or OTA base.

## Hardware sources

- ROCKNIX's [SM6115 build family](https://github.com/ROCKNIX/distribution/tree/21d9dc6759cc3016c2e2e7244574c0e6a5a6bcd8/projects/ROCKNIX/devices/SM6115)
  covers multiple boards. This one is Qualcomm **SM6125** (Kryo 260, Adreno 610).
  Use its [SM6125 Duo Lite DTS](https://github.com/ROCKNIX/distribution/blob/21d9dc6759cc3016c2e2e7244574c0e6a5a6bcd8/projects/ROCKNIX/devices/SM6115/linux/dts/qcom/sm6125-retroid-pocket-duo-lite.dts)
  (BSD-3-Clause) and [Linux config](https://github.com/ROCKNIX/distribution/blob/21d9dc6759cc3016c2e2e7244574c0e6a5a6bcd8/projects/ROCKNIX/devices/SM6115/linux/linux.aarch64.conf).
  Its [SM6115 driver patches](https://github.com/ROCKNIX/distribution/tree/21d9dc6759cc3016c2e2e7244574c0e6a5a6bcd8/projects/ROCKNIX/devices/SM6115/patches/linux) are GPL kernel work with individual headers.
  All 76 are present byte-for-byte with a `4-` prefix. The tested historical tree includes 12 supplemental patches and 10 Banana board patches. The Linux 7.3.5 tarball's SHA-256 is in `SOURCES` and in the [official kernel recipe](https://github.com/ROCKNIX/distribution/blob/21d9dc6759cc3016c2e2e7244574c0e6a5a6bcd8/projects/ROCKNIX/packages/linux/package.mk).
  The later [20261202 release](https://github.com/ROCKNIX/distribution/releases/tag/20261202) has the
  same SM6115 patch tree and Duo Lite DTS but a different Linux config. It is corroboration, not an update pin.
- Keep the measured historical board's microphone lane/VA clock and AW86927 optional haptics additions to
  the original DTS; pair with the headset/DMIC UCM, local kernel audio patches and the proven 48 kHz routes.
  PWM fan's low-temperature defaults cap ordinary noise; hot emergency override remains available.
  Use official RF firmware/board data and Qualcomm remoteproc/QRTR helpers. Do not change country rules or
  advertise improved RF reception before measurements.
- Upper DSI-1 is native 1080×1920 rotated 270°; lower DP-1 is native 1280×960 via WL818S.
  Upper touchscreen `4a88000.i2c` maps to DSI-1; lower `4c80000.i2c` maps to DP-1. Preserve
  separate display size, touch geometry, and fully scoped DRM connector/CRTC ownership.
  The old RG DS default DSI-2, RK3568 DTS/kernel, U-Boot, Rockchip ADC gamepad/IMU, and Mali/Panfrost
  blobs do not support this board. Target ARMv8.0 compatible code (Cortex-A73), Freedreno and Turnip on MSM.
- ROCKNIX userspace options are informative only: do not import Sway, InputPlumber, WirePlumber, its
  `/flash` + `/storage` updater, themes, or distribution artifacts. [ROCKNIX notices](https://github.com/ROCKNIX/distribution/blob/21d9dc6759cc3016c2e2e7244574c0e6a5a6bcd8/LICENSE.md)
  distinguish component licenses, GPL scripts and restricted branding. Preserve Linux and each package's
  license texts and matching source archives; vendor firmware is not relicensed by this port.

## SD-only contract

This target requires a compatible, already working OpenABL external SD boot setup. The [20261101 ROCKNIX image](https://github.com/ROCKNIX/distribution/releases/tag/20261101)
is the historical source of the confirmed OpenABL files, recorded in `openabl-source.json`. No installer scripts, signed bootloader binary or internal storage tools are bundled. [OpenABL 1.2 notices](https://github.com/OpenHandheldCollective/OpenABL/blob/v1.2/LICENSES.md) describe the bootloader and all component licenses; this port does not distribute that executable.

Fresh installation is only to a separately selected expendable SD card. GPT p1 stays at 16 MiB, 256 MiB
FAT16, 512-byte sectors, 8 sectors/cluster, hidden from Windows auto-mount. p2/p3 are 1 GiB A/B
SquashFS roots, with independent GPT PARTUUIDs. p4 is exFAT data. A first boot may allocate and format
p4 only when it does not yet exist. An existing, unmountable partition is not repaired or formatted.
The running root's device-tree profile, SD type, exact partition labels and sizes gate initialization
and A/B writes. `/boot` is mounted read-only until an explicit guarded update transaction. This version family does not consume the older Duo or RG DS update feeds.

## Acceptance

1. Prepare the selected Buildroot source; assert donor hashes/config, a Cortex-A73 target, no Rockchip
   bootloader build hooks, and the intended Qualcomm firmware/ALSA/graphics drivers.
2. Inspect the actual produced image independently: FAT16 BPB, GPT GUIDs/positions/attributes,
   expected BLS kernel/DTB, separate empty data until first boot, no OpenABL or eMMC files.
3. Use file-backed A/B fixtures for both directions, wrong boards/versions, bad hashes, mounted or
   wrong inactive disk, interrupted writes, readback corruption, stale boot entries and unchanged user data.
4. On an expendable card, verify real boot, both panels/touches, gamepad, sleep/wake, fan/thermal
   emergency policy, Wi-Fi and Bluetooth, speaker/headphone/capture and privacy-safe log scope.
   Windows reinsertion after poweroff is separate from Rufus-first boot. Neither is claimed by tests here.

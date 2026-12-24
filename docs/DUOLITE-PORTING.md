# Duo Lite port: scope and gates

This is a fresh port derived from **our RG DS v0.8.0.41**, not a continuation of
the old Duo fork. `rgds-base` is the immutable reference commit
`c7fbeb2a728c99e79fb744cd1265351296e4b0c4`. The old Duo trial `v0.8.0-alpha.5`
(`75082d42dae3904f8335be9c1d5361359cce4e85`) remains a donor reference, not an
update predecessor. The Alpha.6 recovery source was archived, not released.

## Boundary

| Area | Source of truth |
|---|---|
| Menu, game properties, launcher policies, supported save formats, assets, translations, Store, SA menus | RG DS .41; retain common logic, board-gate hardware adaptation |
| Qualcomm kernel, DTS, physical panel/touch/input, firmware service and SD layout | ROCKNIX SM6115 device package and verified previous Duo board |
| Upper panel | DSI-1 portrait 1080×1920; logical 1920×1080 after 270° rotation |
| Lower panel | DP-1 native 1280×960; independent connector/CRTC/stride, touch and ownership |
| GPU | Qualcomm Adreno 610, Freedreno / Turnip; ARMv8-A-compatible AArch64 CPU profile, no Rockchip/Mali/Panfrost assumptions |
| Audio | Qualcomm Q6ASM/AFE/ADM, WCD937x SoundWire, matched Duo DTS/UCM, speaker/headphone/microphone; keep blocking PCM work off UI |
| Boot | qualified removable SD only, known FAT16 256 MiB at 16 MiB, 1 GiB A/B, exFAT data; no automatic Android/internal-EFS/OpenABL writes |
| OTA | dedicated new project and package family `duolite-rgds-v1` (also the payload board identifier; runtime hardware board remains `duolite`), initial development version `0.8.0.41-duo-alpha.1`; no cross-updates with old Duo or RG DS |

Pinned donor references (confirm exact file licenses before distribution):
- [ROCKNIX kernel/device source](https://github.com/ROCKNIX/distribution/tree/21d9dc6759cc3016c2e2e7244574c0e6a5a6bcd8/projects/ROCKNIX/devices/SM6115).
- [ROCKNIX release 20261101](https://github.com/ROCKNIX/distribution/releases/tag/20261101), approved external OpenABL reference only.
- [Existing Duo board source](https://github.com/dj5927/bananaos_duo/tree/75082d42dae3904f8335be9c1d5361359cce4e85/overlay/buildroot/board/duolite).
- [New project RG DS baseline](https://github.com/dj5927/BananaLinux-DuoLite/tree/rgds-base).

## First qualification sequence

1. Select only Duo board in Buildroot, pin kernel, display/audio/device profiles and
   licensed packages. Reject inherited Rockchip U-Boot, RTC, ADC joypad, storage
   install hooks, internal-disk boot writes, ARMv8.2-only binaries, old OTA feeds.
2. Produce a source-reproducible fresh SD image with removable-only boot policy.
   Validate GPT/FAT16 geometry, A/B slot sizes and root ownership. Never copy
   an unlicensed signed bootloader or automatically install one.
3. Test unequal top/bottom framebuffer, touch coordinates, lease and handback,
   input/lid/audio power, network, safe fan policy and boot. No inherited RG DS
   native app is shipped merely because it exists in the source.
4. Verify common .41 launcher preparation before any Duo-specific backend selection:
   settings, saves, folder aliases, input, menus. Test per-frontend command contract
   and actual selected engine, do not replay a failed game silently.
5. Verify route/audio and display timing under injected delays and negative
   hardware conditions. Host and emulated checks are not physical performance proof.
6. Only after the fresh image and package family are checked, enable a dedicated
   Duo OTA workflow. Never publish a partial image, stable-channel mutation or
   old-fork update. Physical device validation remains separate.

Inherited RG DS CI and Pages workflows are removed from the new development
branch; the exact baseline retains them. Actions stay disabled until the Duo-only
workflow is reviewed. No inherited credentials, existing release assets or user
ROM/save files are required or copied.

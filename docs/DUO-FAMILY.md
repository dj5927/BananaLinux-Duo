# Retroid Pocket Duo family — support plan

This repository will maintain one RG DS .41-derived common application layer,
with independent hardware targets and release families. The following is
verified product and donor evidence, **not a statement that the new port boots
on these devices**.

| Retail model | Platform | Upper / lower display | Board profile / OTA family |
|---|---|---|---|
| Pocket Duo Lite | QCS6125 (SM6125), Adreno 610 | TFT 1080p60 / TFT 960p60 | `duolite` / `duolite-rgds-v1`; active first hardware qualification |
| Pocket Duo Lite Plus | Q-7790 (SM7750), Adreno 722 | TFT 1080p60 / TFT 960p60 | distinct board planned; no image or OTA until verified |
| Pocket Duo | Q-7790 (SM7750), Adreno 722 | AMOLED 1080p120 / AMOLED 960p120 | distinct board planned; no image or OTA until verified |

The two SM7750 models have a shared SoC but distinct display, touch, input
(e.g. digital vs analog triggers), firmware and board identity. They cannot use
the first SM6125 image or each other's DTB merely because they have similar
screens. Support for each must be admitted through an exact device-compatible
profile and verified storage/boot/lease ownership. Do not assume the Lite's
connector names, rotation, 60 Hz, removable storage name or SD geometry.
Use distinct release packages and reject cross-model updates.

Primary references:
- [Retroid official Duo Lite and Lite Plus specs](https://www.goretroid.com/collections/frontpage/products/retroid-pocket-duo-lite-handheld)
- [Retroid official Duo specs](https://www.goretroid.com/collections/retro-game-system/products/retroid-pocket-duo-handheld)
- [Armada supported devices](https://armadaos.dev/devices/supported-devices/) lists both SM7750 models.
- [Retroid Linux source](https://github.com/RetroidPocket/linux/tree/retroidpocket/v7.3), pinned candidate `2209a42da1a891d0d140293f5831c50e4aa9cc61`.
- [Armada source](https://github.com/armada-os/armada/tree/ace4239ce689e4dc24eea1dca7f45684eb9e9702)
  has separate SM7750 board work. Published release support and current source
  must be verified separately; import only applicable kernel/device pieces.
  No entire SteamOS/Armada userspace, signed bootloader installers or vendor
  firmware redistributions are assumed permitted.

Prioritize the Lite fresh image/boot test while preparing SM7750 device-specific
profiles in parallel. Common UI and save/menu logic must not be copied into
independent per-device forks. Never bypass board/OTA guards, and never write
internal Android or EFS storage.

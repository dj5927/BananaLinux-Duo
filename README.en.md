# BananaOS Duo

[한국어](README.md) · **English**

[SD installation image](https://github.com/dj5927/BananaLinux-Duo/releases/tag/duolite-sd-0.8.0.42-beta25) · [Latest beta update](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.42-beta59) · [All releases](https://github.com/dj5927/BananaLinux-Duo/releases) · [Report an issue](https://github.com/dj5927/BananaLinux-Duo/issues)

BananaOS Duo is community-built Linux custom firmware for the **Retroid Pocket Duo family**. It adapts the menu, game library, settings and launcher architecture of the [BananaOS RG DS Korean edition](https://github.com/dj5927/BananaLinux) to Qualcomm-based dual-screen handhelds. It is not official Retroid firmware.

## Supported devices

| Device | Status | Installation and updates |
| --- | --- | --- |
| **Retroid Pocket Duo Lite** (SM6125) | 🟢 Beta support | External microSD image and dedicated beta OTA available |
| **Retroid Pocket Duo** (SM7750) | 🟡 In development | Public installation release in preparation |
| **Retroid Pocket Duo Lite Plus** (SM7750, Plus) | 🟡 In development | Public installation release in preparation |

Do not install the Duo Lite firmware on Duo or Plus. Display, touch, input, boot and power requirements differ by model. Each needs its own qualified release. See the [device support plan](docs/DUO-FAMILY.md).

## Development status

**As of 29 December 2026 · Duo Lite 0.8.0.42 Beta 59**

- **Dual screens:** Work on independent panel output, transitions, per-game display settings and settings menus is ongoing.
- **Games and emulators:** BananaFront and RetroArch cores, alongside standalone emulators, are being adapted for the hardware. Published betas contain changes for GBA DS, PPSSPP, Flycast, Saturn, PS2, EasyRPG and 3DS. See [Beta 25](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.42-beta25) and [Beta 37](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.42-beta37).
- **3DS optimization:** Recent betas improve the system OpenGL rendering path and game-specific processing. Beta 59 includes throughput comparisons on a physical Duo Lite, limited to selected game segments; full installation, reboot and complete game compatibility were not established by those tests. See [measurements and limitations](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.42-beta59).
- **Localization and shared features:** The goal is to retain the RG DS Korean edition's localized UI, common menus and save-management conventions, extending support as model-specific compatibility and performance are verified.

This is still a **beta**. Emulator performance, graphics, sound, suspend/resume and long-session stability remain under testing. Features can vary by release; full compatibility with every game or device is not guaranteed.

## Supported systems and emulators

Based on [Duo Lite 0.8.0.42 Beta 59](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.42-beta59). The actual published OTA's system registry, packaged modules and launch routes were inspected: **31 configured ROM folder paths, 21 general-purpose Libretro cores and 14 standalone emulators/game engines** were identified. The core and SA binaries are all ARM64 ELF files.

**Cores** are Libretro modules used with BananaFront or RetroArch; **SA** means a standalone emulator or game engine. **†** identifies a device-specific experimental launch route. Inclusion does not guarantee that every game has been validated on physical hardware.

### Nintendo

| System | ROM folder | Core (Libretro) | Standalone (SA) |
| --- | --- | --- | --- |
| **Nintendo DS** | `roms/nds` | – | BananaDS † · SuperDrastic † |
| **Nintendo 3DS** | `roms/3ds` | – | Peel 3DS |
| **Nintendo 64** | `roms/n64` | Mupen64Plus-Next | – |
| **Super Nintendo / Super Famicom** | `roms/snes` | Snes9x | – |
| **NES / Famicom** | `roms/nes` | BananaNES · FCEUmm | – |
| **Game Boy / Game Boy Color** | `roms/gb` · `roms/gbc` | Gambatte · mGBA | – |
| **Game Boy Advance** | `roms/gba` | gpSP · mGBA | GBA DS † |
| **Game & Watch** | `roms/gameandwatch` | – | MAME (Game & Watch) |

### PlayStation · Sega

| System | ROM folder | Core (Libretro) | Standalone (SA) |
| --- | --- | --- | --- |
| **PlayStation (PS1)** | `roms/psx` | PCSX ReARMed · SwanStation | DuckStation † |
| **PlayStation Portable (PSP)** | `roms/psp` | – | PPSSPP 2.0.2 † |
| **PlayStation 2 (PS2)** | `roms/ps2` | – | ARMSX2 † |
| **Mega Drive / Genesis** | `roms/megadrive` | PicoDrive · Genesis Plus GX | – |
| **Sega Saturn** | `roms/saturn` | – | Yaba Sanshiro (Pirry) † |
| **Dreamcast** | `roms/dreamcast` | – | Flycast † |

### Arcade · Other consoles

| System | ROM folder | Core (Libretro) | Standalone (SA) |
| --- | --- | --- | --- |
| **PC Engine / PC Engine CD** | `roms/pcengine` · `roms/pcenginecd` | Beetle PCE Fast | – |
| **WonderSwan / WonderSwan Color** | `roms/wonderswan` · `roms/wonderswancolor` | Beetle WonderSwan | – |
| **Neo Geo Pocket / Neo Geo Pocket Color** | `roms/ngp` · `roms/ngpc` | Beetle NeoPop | – |
| **Arcade (including Neo Geo and CPS)** | `roms/fbneo` | FinalBurn Neo (FBNeo) | – |

### Computers · Game engines

| System | ROM folder | Core (Libretro) | Standalone (SA) |
| --- | --- | --- | --- |
| **MS-DOS** | `roms/dos` | DOSBox Pure | – |
| **NEC PC-98** | `roms/pc98` | Kairo98 | Kyuhachi X † |
| **MSX** | `roms/msx` | blueMSX | – |
| **Commodore 64** | `roms/c64` | VICE x64sc | – |
| **ZX Spectrum** | `roms/zxspectrum` | Fuse | – |
| **PICO-8** | `roms/pico-8` | Fake-08 | – |
| **RPG Maker 2000 / 2003** | `roms/easyrpg` | – | EasyRPG Player |
| **RPG Maker XP / VX / VX Ace** | `roms/mkxp` | – | mkxp-z |
| **ScummVM adventure games** | `roms/scummvm` | – | ScummVM |

**Usage notes**

- For systems with multiple emulators, use the available options in **Settings → Other systems → Emulator** or the game-list **X** menu.
- **DS:** This list covers standard DS game launch routes, not DSi-exclusive games, NAND support or NanoDS.
- **3DS:** Peel is launched separately; its internal OpenGL/Vulkan cores are not counted among the 21 general-purpose Libretro modules.
- **PSP:** PPSSPP is standalone only. **PC-98:** Kairo98 and standalone Kyuhachi X are included; NP2kai is not bundled in the listed build.
- Some systems require user-supplied BIOS files. **Ports** (`roms/ports`) uses PortMaster, a separate installation and launch environment; compatibility varies by port.
- Duo and Plus remain in development; do not use this table as their compatibility list.

## Getting started (Duo Lite only)

**Boot prerequisite:** A device-appropriate ABL setup is required before booting BananaOS Duo from external microSD. This document does not cover ABL installation or modification.

### New installation

1. From the [Beta 25 full SD image](https://github.com/dj5927/BananaLinux-Duo/releases/tag/duolite-sd-0.8.0.42-beta25), download `banana-duolite-rgds-0.8.0.42-beta25.img.gz` and the checksum file.
2. Back up files and saves. Use a spare microSD card; **writing the image erases the selected card**. Verify SHA-256 and follow the release's instructions for writing it to external SD.
3. Boot on the appropriate device with a compatible external-SD boot environment. Allow first-boot initialization to finish. Do not overwrite internal Android storage or bootloaders.
4. New-card physical boot and subsequent OTA installation for that full image were not verified by its release tests.

### Updating an existing installation

- Check your model and installed version, then select the beta channel in system updates.
- Starting from Beta 25, consult [Beta 37](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.42-beta37) and [Beta 59](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.42-beta59) for the supported upgrade sequence. Beta 59 notes list Beta 37–52 as eligible predecessors.
- Use `.img.gz` for new installations and `.update.tar` for compatible updates. A source-code ZIP is not a flashable image. Never mix RG DS, old Duo fork or different Duo model update packages.

## Development and source code

The default `main` branch is a reviewed public **source preview**, not a complete reconstruction of the released firmware. Its 14 configured Libretro candidates are not a verified installation or compatibility list. Standalone emulator work is at varying stages. Consult each release and its accompanying documentation for the exact modified source, configuration and component notices.

- [Duo Lite port architecture](docs/DUOLITE-PORTING.md)
- [Duo family support plan](docs/DUO-FAMILY.md)
- [Public source build scope and requirements](docs/DUOLITE-PUBLIC-SOURCE-CANDIDATE.md)
- [Component source pins and licenses](docs/PUBLIC-PREVIEW-COMPONENTS.md)
- [Contributing](CONTRIBUTING.md)

The public source build profile remains incomplete and cannot independently produce a bootable image. Existing verification and build restrictions remain in place.

## Reporting issues

Use [Issues](https://github.com/dj5927/BananaLinux-Duo/issues) with your device, firmware version, emulator, reproduction steps and relevant logs. Remove personal information and credentials; do not attach private saves or game files to public reports.

## Credits and licenses

- [BananaLinux](https://github.com/Bananalinux/BananaLinux) — original BananaOS by JorreFog and community contributors.
- [BananaOS RG DS Korean edition](https://github.com/dj5927/BananaLinux) — shared UI, localization and application-layer base.
- [ROCKNIX](https://github.com/ROCKNIX/distribution) / [ROCKNIXDS](https://github.com/JorreFog/ROCKNIXDS) — hardware-related source and UI donors.
- [Armada](https://github.com/armada-os/armada) — reference project for SM7750 support research.
- [Peel 3DS](https://github.com/ievy3/Peel) and other emulator projects — thanks to their original authors and contributors.

BananaOS's own MIT-licensed code retains the original [MIT license](LICENSE). Linux, emulators, external libraries, fonts, artwork and other components retain their own copyrights, conditions and notices; see [THIRD_PARTY.md](THIRD_PARTY.md) and the corresponding component licenses. Some components carry non-commercial or other restrictions; MIT does not blanket-license all release contents. This project does not grant rights to game ROMs or BIOS files.

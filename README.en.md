# BananaOS Duo

[한국어](README.md) · **English**

[Stable update 0.8.0.51](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.51) · [Full SD image 0.8.0.50](https://github.com/dj5927/BananaLinux-Duo/releases/download/v0.8.0.50/banana-duolite-rgds-0.8.0.50.img.gz) · [Update SHA-256](https://github.com/dj5927/BananaLinux-Duo/releases/download/v0.8.0.51/SHA256SUMS-duolite-rgds.txt) · [Report an issue](https://github.com/dj5927/BananaLinux-Duo/issues)

BananaOS Duo is community-built Linux custom firmware for the **Retroid Pocket Duo family**. It adapts the menu, game library, settings and launcher architecture of the [BananaOS RG DS Korean edition](https://github.com/dj5927/BananaLinux) to Qualcomm-based dual-screen handhelds. It is not official Retroid firmware.

## Supported devices

| Device | Status | Installation and updates |
| --- | --- | --- |
| **Retroid Pocket Duo Lite** (SM6125) | 🟢 Stable 0.8.0.51 | Install the 0.8.0.50 image, then update once |
| **Retroid Pocket Duo** (SM7750) | 🟡 In development | Public installation release in preparation |
| **Retroid Pocket Duo Lite Plus** (SM7750, Plus) | 🟡 In development | Public installation release in preparation |

Do not install the Duo Lite firmware on Duo or Plus. Display, touch, input, boot and power requirements differ by model. Each needs its own qualified release. See the [device support plan](docs/DUO-FAMILY.md).

## Duo Lite stable update 0.8.0.51

**For a new installation, boot the [0.8.0.50 full SD image](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.50) and run System Update once.** If you already have 0.8.0.50, update directly.

- During initial NUP preparation, Peanuts Native shows progress by stage, temperature and charge status on the lower display. Stages with unknown totals show elapsed time.
- Fan speed ramps up above 65°C and reaches the board maximum at 80°C. The rumble waveform now runs at about 165Hz.
- When booting from internal storage with a game SD mounted, the latest 512KiB of each of `banana-ui.log` and `game.log` are copied to `/run/sd2/banana/logs/`. Deleted copies are recreated. Review game names and paths before sharing logs.

## First stable release for Duo Lite

**1 January 2027 · Duo Lite 0.8.0.50**

- **Tube-AIO** lets you browse on the lower display and play video on the upper display. It prefers Korean audio when available.
- **3DS** reuses work across repeated graphics commands and prioritizes shaders needed in the current frame. Peanuts Native retains the Korean Resonance optimizations.
- **Mega Drive** fixes launch checks for some BIN, SMD and archived ROMs in Genesis Plus GX. Each core keeps its own saves.
- **WinSCP and SFTP** expose `/Internal` and `/SD`. Use `/roms2`, `/bios2`, `/saves2` and `/states2` for the corresponding folders on SD.

When booted from SD, `/SD` points to the current card. With an internal installation and no card, `/SD` shows a notice. The existing `/data` and `/roms` paths keep their behavior.

## Supported systems and emulators

Use the following folder and launcher guide for Duo Lite. Compatibility and speed vary by system and game.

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
| **Peanuts Native** | `roms/peanuts` | – | Peanuts Native |

**Usage notes**

- For systems with multiple emulators, use the available options in **Settings → Other systems → Emulator** or the game-list **X** menu.
- **DS:** This list covers standard DS game launch routes, not DSi-exclusive games, NAND support or NanoDS.
- **3DS** launches through Peel, which uses its own OpenGL and Vulkan modules.
- **PSP:** PPSSPP is standalone only. **PC-98:** Kairo98 and standalone Kyuhachi X are included; NP2kai is not bundled in the listed build.
- Some systems require user-supplied BIOS files. **Ports** (`roms/ports`) uses PortMaster, a separate installation and launch environment; compatibility varies by port.
- Duo and Plus remain in development; do not use this table as their compatibility list.

## Getting started (Duo Lite only)

**Boot prerequisite:** A device-appropriate ABL setup is required before booting BananaOS Duo from external microSD. This document does not cover ABL installation or modification.

### New installation

1. Download the [full SD image](https://github.com/dj5927/BananaLinux-Duo/releases/download/v0.8.0.50/banana-duolite-rgds-0.8.0.50.img.gz) and [SHA-256 checksums](https://github.com/dj5927/BananaLinux-Duo/releases/download/v0.8.0.50/SHA256SUMS.txt).
2. Back up your files and check SHA-256. Extract the `.img` and write it to a spare microSD with a disk imaging tool. **Writing the image erases the selected card.**
3. Boot on the appropriate device with a compatible external-SD boot environment. Allow first-boot initialization to finish. Do not overwrite internal Android storage or bootloaders.
4. Both slots start on 0.8.0.50. Rolling back requires a different version in the other slot.
5. Connect to Wi-Fi and power. Install **0.8.0.51** from **System Update**, then check the version after reboot.

### Updating an existing installation

- From **0.8.0.50** or **0.8.0.42 beta75–89**, back up your data, connect to power and select **0.8.0.51** in System Update. You can leave test releases disabled. No card rewrite is needed.
- On beta74, use the [three local update files for 0.8.0.50](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.50) first, then update to 0.8.0.51. Earlier releases are outside the direct upgrade range.
- For a [local update](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.51), put the intact `.update.tar` and its matching `.release-manifest.json` and `.release-manifest.sig` in `/data/banana/updates/`. Keep all three filenames unchanged.
- The update passed signature checks, ARM64 simulations and A/B update and rollback tests on disposable disks. OTA installation and reboot on a physical device are still unverified for 0.8.0.51.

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

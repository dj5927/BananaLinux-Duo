# BananaOS Duo

[한국어](README.md) · **English** · [Setup and updates](#setup-and-updates) · [Emulators](#emulators) · [RPG Maker and game engines](#rpg-maker-and-game-engines) · [Storage and logs](#storage-and-logs) · [Report an issue](https://github.com/dj5927/BananaLinux-Duo/issues)

BananaOS Duo is community-built Linux firmware for dual-screen handhelds, based on the [Korean edition of BananaOS for RG DS](https://github.com/dj5927/BananaLinux). Play on the upper display and use the lower one for menus and per-game settings. This project is independent of Retroid.

> [!IMPORTANT]
> **The stable release is for Retroid Pocket Duo Lite (SM6125) only.** The standard Duo and Duo Lite Plus (SM7750) are in development. Do not install these files on either model or on RG DS.

| Starting point | What to do |
| --- | --- |
| New installation | Boot the [0.8.0.50 full SD image](https://github.com/dj5927/BananaLinux-Duo/releases/download/v0.8.0.50/banana-duolite-rgds-0.8.0.50.img.gz), then **update once to 0.8.3.12** |
| Stable 0.8.0.50–0.8.0.53, 0.8.3.1–0.8.3.11 or 0.8.0.42 beta 89 | Install [stable 0.8.3.12](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.12) from **System Update** |
| 0.8.0.42 beta 74–88 | [Install 0.8.0.50 manually](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.50), then update to 0.8.3.12 |

## Setup and updates

### New installation

You need a **Duo Lite ABL setup** that supports booting from an external microSD card. The [first stable release](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.50) includes the full image, checksums and installation instructions.

1. Back up your ROMs, BIOS files and saves. Prepare a spare microSD card. **Writing the image erases all data on the selected card.**
2. Check the `.img.gz` file against the [SHA-256 list](https://github.com/dj5927/BananaLinux-Duo/releases/download/v0.8.0.50/SHA256SUMS.txt) and extract it once. Confirm that your imaging tool targets the external microSD card, then write the `.img` file.
3. Boot from SD and keep power connected until initialization finishes. Both A and B slots start on 0.8.0.50.
4. Connect to Wi-Fi and power. Open **Settings → System → System Update** and install **0.8.3.12**. Check the version after reboot.

### Updating an existing installation

Back up your data and connect to power before running System Update. Stable updates appear even with test releases disabled. You can keep your existing SD or internal installation. Rollback is available when the other slot contains an earlier version.

<details>
<summary>Manual updates and internal storage precautions</summary>

- Download three files from [stable 0.8.3.12](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.12) — the `.update.tar` and the two matching files with `.release-manifest.json` and `.release-manifest.sig` appended to its name. [Verify the TAR checksum](https://github.com/dj5927/BananaLinux-Duo/releases/download/v0.8.3.12/SHA256SUMS-duolite-rgds.txt).
- Keep the filenames unchanged and leave the archive intact. Put the files together in `/data/banana/updates/` and select the package in System Update. For beta 74–88, use the three files from 0.8.0.50 first. Earlier versions cannot update directly.
- Internal installation is optional and available in Settings after booting from SD. It changes internal partitions. **Reinstalling to internal storage can erase Android and internal BananaOS data.** Use System Update for upgrades.

</details>

## Emulators

Paths start at the root of the game SD card. When there are multiple choices, **bold** marks the factory default. Libretro cores run in BananaFront or RetroArch. Standalone (SA) emulators run as separate programs. **†** marks device-specific experimental launchers. The extensions are examples. Some systems need BIOS files you supply. Compatibility and performance vary by game.

- **System defaults** are under Settings → Other systems → Emulators. For **per-game settings**, highlight a game and press **X**. Game-specific choices take priority on the next launch.
- **PS1** lets you choose **DuckStation SA** as the default emulator. Press **X** on PlayStation and open the emulator selector. Per-game choices take priority. This DuckStation SA build supports CHD, CUE and PBP. Choose another core for M3U playlists.
- **PS2** starts with ARMSX2. To use 2wist, open **PlayStation 2 → Default emulator and PS2 settings** and select **2wist**. Memory cards and save states are separate for each emulator. The **ARMSX2** FPS option under **Display** is independent of 2wist.
- **DS** games must be compatible, uncompressed `.nds` files to use SuperDrastic. This list excludes DSi-exclusive games and NAND support.
- **3DS** uses Peel 3DS. Press **X** on a game to manage CIA content and mods. The defaults are **Vulkan and Gamma 27**. Saved choices remain in place and per-game choices take priority. In game, open **F → Graphics → Advanced settings**. Use Left/Right, A or touch to edit values. Press Y to clear the selected override. Restart the game to apply changes. The OpenGL ES and Vulkan drivers are selected separately.
- **Graphics settings** open with **X** on a system or game. Choose a backend to see compatible drivers. Per-game settings take priority on the next launch. ARMSX2 and Peanuts Native use Vulkan and let you select the driver.
- **Freedreno Gamma 27** is available for Peel 3DS, 2wist, PPSSPP, DuckStation, Flycast, Yaba Sanshiro and OpenGL ports. Choose **OpenGL or OpenGL ES → Driver → Freedreno Gamma 27**, then restart the game. Results can vary by game. Select **Freedreno** to switch back.
- **Ports** let you select a driver for the game’s API under **X → Screen**. Choose **OpenGL (Zink)** to run an OpenGL game through Vulkan. PortMaster itself uses Freedreno.
- **2wist 0.1.9** defaults to native Vulkan with Gamma 610 · 27. For Freedreno, choose **Screen → 2wist · Graphics backend → OpenGL**. Saved Zink settings are preserved. Compiling shaders can cause brief stutter after switching drivers.
- **FBNeo** includes 17,484 game titles. The launcher checks your custom name first, then the game title in `gamelist.xml`, the built-in catalogue and finally the filename. Keep the original ROM filenames.

### Nintendo

| System | Game folder | Libretro core | Standalone (SA) | Formats |
| --- | --- | --- | --- | --- |
| Nintendo DS | `roms/nds` | — | **BananaDS 0.6.0** † · SuperDrastic † | `.nds` |
| Nintendo 3DS | `roms/3ds` | — | Peel 3DS 0.3.5 | `.3ds` `.cci` `.cxi` |
| Game Boy Advance | `roms/gba` | **gpSP** · mGBA | GBA DS † | `.gba` |
| Game Boy | `roms/gb` | **Gambatte** · mGBA | — | `.gb` |
| Game Boy Color | `roms/gbc` | **Gambatte** · mGBA | — | `.gbc` |
| Nintendo 64 | `roms/n64` | Mupen64Plus-Next | — | `.z64` `.n64` `.v64` |
| SNES / Super Famicom | `roms/snes` | Snes9x | — | `.sfc` `.smc` |
| NES / Famicom | `roms/nes` | **BananaNES** · FCEUmm | — | `.nes` |
| Game & Watch | `roms/gameandwatch` | — | MAME (Game & Watch) | `.zip` |

### PlayStation · SEGA · Arcade

| System | Game folder | Libretro core | Standalone (SA) | Formats |
| --- | --- | --- | --- | --- |
| PlayStation 2 | `roms/ps2` | — | **ARMSX2** † · 2wist | `.iso` `.chd` `.cso` |
| PSP | `roms/psp` | — | PPSSPP 2.0.2 † | `.iso` `.cso` `.chd` `.pbp` |
| PlayStation (PS1) | `roms/psx` | **PCSX ReARMed** · SwanStation | DuckStation † | `.chd` `.cue` `.pbp` `.m3u` |
| Dreamcast | `roms/dreamcast` | — | Flycast † | `.chd` `.gdi` `.cdi` `.cue` |
| Sega Saturn | `roms/saturn` | — | Yaba Sanshiro (Pirry) † | `.chd` `.cue` `.iso` `.m3u` |
| Mega Drive / Genesis | `roms/megadrive` | **PicoDrive** · Genesis Plus GX | — | `.md` `.bin` `.smd` `.zip` |
| Arcade (Neo Geo, CPS) | `roms/fbneo` | FinalBurn Neo (FBNeo) | — | `.zip` `.7z` |

### Other consoles and handhelds

| System | Game folder | Libretro core | Standalone (SA) | Formats |
| --- | --- | --- | --- | --- |
| PC Engine / TG-16 | `roms/pcengine` | Beetle PCE Fast | — | `.pce` |
| PC Engine CD | `roms/pcenginecd` | Beetle PCE Fast | — | `.cue` `.chd` `.m3u` |
| WonderSwan | `roms/wonderswan` | Beetle WonderSwan | — | `.ws` |
| WonderSwan Color | `roms/wonderswancolor` | Beetle WonderSwan | — | `.wsc` |
| Neo Geo Pocket | `roms/ngp` | Beetle NeoPop | — | `.ngp` |
| Neo Geo Pocket Color | `roms/ngpc` | Beetle NeoPop | — | `.ngc` `.ngpc` |

### Computers and fantasy consoles

| System | Game folder | Libretro core | Standalone (SA) | Formats |
| --- | --- | --- | --- | --- |
| NEC PC-98 | `roms/pc98` | **Kairo98** | Kyuhachi X † | `.hdi` `.nhd` `.fdi` `.d88` |
| MS-DOS | `roms/dos` | DOSBox Pure | — | `.dosz` `.zip` `.exe` `.conf` |
| MSX | `roms/msx` | blueMSX | — | `.rom` `.dsk` `.cas` |
| Commodore 64 | `roms/c64` | VICE x64sc | — | `.d64` `.tap` `.prg` |
| ZX Spectrum | `roms/zxspectrum` | Fuse | — | `.tap` `.tzx` `.z80` |
| PICO-8 | `roms/pico-8` | Fake-08 | — | `.p8` `.p8.png` |

## RPG Maker and game engines

Copy **one complete folder per RPG Maker game**. For example, a game at `roms/mkxp/Game Title/Game.ini` can be detected when the folder contains the full game data. Keep the graphics, audio and other data alongside the game.

| Type | Game folder | Engine | What to copy |
| --- | --- | --- | --- |
| RPG Maker 2000 / 2003 | `roms/easyrpg` | EasyRPG Player | A folder containing `RPG_RT.ldb` and `RPG_RT.lmt` |
| RPG Maker XP / VX / VX Ace | `roms/mkxp` | mkxp-z | A folder containing `Game.ini` or a project file |
| RPG Maker MV / MZ | `roms/mkxp` | PMJS | Keep `index.html`, `data` and `js` in place. Preserve the `www` folder if present. |
| Adventure games | `roms/scummvm` | ScummVM | Game data and a `.scummvm` launcher file |
| Peanuts Native | `roms/peanuts` | Peanuts Native | The original `.nup` file for a supported game |
| Ports | `roms/ports` | Ports / PortMaster | The `.sh` launch script and its game data folder |

- **MKXP** lists games from XP through MZ together. The launcher selects the engine from the folder contents. Compatibility varies with game-specific scripts and plugins.
- **Peanuts Native** requires a matching game profile. If the game needs conversion on first launch, the lower screen shows progress by stage. Connect to power and allow space for the original file, converted data and temporary files. Conversion keeps the original NUP.
- **PortMaster** is a separately installed tool for managing ports. Some games require you to supply the original data.

## Storage and logs

| WinSCP / SFTP path | Contents |
| --- | --- |
| `/Internal` · `/SD` | Internal storage and the external SD card. When booted from SD, `/SD` points to the current card. |
| `/roms2` · `/bios2` | ROMs and BIOS files on the game SD card |
| `/saves2` · `/states2` | In-game saves and emulator save states on the game SD card |
| `/data/banana/logs/` | Main logs, including `banana-ui.log` and `game.log` |
| `/run/sd2/banana/logs/` | Logs on the game SD card when booted from internal storage |

The existing `/data` and `/roms` paths still work. When booted internally without a card, `/SD` shows a notice. Starting with 0.8.0.51, the system copies the latest 512 KiB of each main log to the mounted card and recreates deleted copies.

When [reporting an issue](https://github.com/dj5927/BananaLinux-Duo/issues), include your model, firmware version, boot method, game, emulator and steps to reproduce it. Remove personal and account details from relevant logs before attaching them. Keep ROMs, BIOS files and saves private.

## Stable releases

- **[0.8.3.12 · Update](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.12)** — SuperDrastic now selects a 64 KiB EEPROM for Dragon Quest IV. If the existing save has an incompatible size, the launcher leaves it intact and uses a separate folder.
- **[0.8.3.11 · Update](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.11)** — Reduced input latency in BananaDS and improved dual-screen frame rates at 3× and 4×.
- **[0.8.3.10 · Update](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.10)** — Fixed BananaDS closing after loading a ROM and before displaying its first frame. Rendering scale and saves are preserved.
- **[0.8.3.9 · Update](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.9)** — Added Freedreno Gamma 27 for OpenGL and OpenGL ES with system and per-game selection.
- **[0.8.3.8 · Update](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.8)** — Separate graphics backend and driver options. Added 17,484 built-in FBNeo titles.
- **[0.8.3.7 · Update](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.7)** — 2wist 0.1.9 adds native Vulkan with Gamma 27 as its default. ARMSX2 includes rendering and timing fixes. Peel 3DS gains 4:3 Vert+ on Vulkan and fixes for loading save states.
- **[0.8.3.6 · Update](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.6)** — Choose DuckStation SA as the PS1 default and edit advanced 3DS settings in game. 3DS now defaults to Vulkan with Gamma 27. ARMSX2 gains an FPS display option. Built-in vibration is about 30% weaker.
- **[0.8.3.5 · Update](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.5)** — Removes automatic 3DS settings tied to game IDs and filenames. You can now change CPU speed, shader options, frame skipping and other settings for each game.
- **[0.8.3.4 · Update](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.4)** — Fixes an exit after loading a PS2 game in 2wist with Zink. Each Vulkan driver now uses its own graphics cache.
- **[0.8.3.3 · Update](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.3)** — Places driver controls together for ports, adds optional Zink drivers to 2wist, respects your 3DS graphics selection and records battery diagnostics locally.
- **[0.8.3.2 · Update](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.2)** — Updates BananaDS to 0.6.0, adds per-game Vulkan driver selection, keeps local menu audio ready while the screen is dim and removes the tilde before the battery percentage.
- **[0.8.3.1 · Update](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.1)** — The launcher frees more memory when a game starts. The first touch that wakes the lower screen no longer activates a menu item. This update also improves 3DS and Dreamcast artwork, ZIP handling, download resumption, Bluetooth reconnection and SD update checks.
- **[0.8.0.53 · Update](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.53)** — Fixed vertical lines on the lower screen while moving in Dragon Quest XI dungeons on 3DS. Reduced stutter during the blacksmith dialogue and the weather vane sequence in the Korean release of The Legend of Zelda – A Link Between Worlds.
- **[0.8.0.52 · Update](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.52)** — Fixed volume buttons changing brightness after releasing F in ports and a Vulkan shader version mismatch during first launch of Resonance in Peanuts Native. If you saw this error, keep the NUP and conversion folder and try again after updating.
- **[0.8.0.51 · Update](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.51)** — Adds Peanuts conversion progress and battery voltage information, ramps up fan speed above 65°C to reach maximum at 80°C, tunes rumble to about 165 Hz and restores missing log copies on the game SD card.
- **[0.8.0.50 · First stable release](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.50)** — Tube-AIO lets you browse on the lower screen while video plays on the upper screen. It prefers Korean audio when available. This release improves 3DS shader preparation, optimizes the Korean version of Resonance in Peanuts Native and fixes launch checks for some Mega Drive games in Genesis Plus GX. Each core keeps separate saves.

We used a synthetic DS program with the bundled DraStic executable on a PC to check writes and reads across restarts. We tested update and rollback on virtual SD and internal storage. We have not tested this fix on a physical device or with the Korean game.

## Development

The `main` branch is a public source preview. The current public build configuration cannot reproduce the entire release image. The lists above reflect the launchers and settings in the stable Duo Lite firmware. See each release and `/usr/share/licenses/` on the device for source changes and component notices.

- [Duo Lite port architecture](docs/DUOLITE-PORTING.md) · [Device support plan](docs/DUO-FAMILY.md)
- [Public build scope](docs/DUOLITE-PUBLIC-SOURCE-CANDIDATE.md) · [Components and licenses](docs/PUBLIC-PREVIEW-COMPONENTS.md) · [Contributing](CONTRIBUTING.md)

## Credits and licenses

- [BananaLinux](https://github.com/Bananalinux/BananaLinux) — original BananaOS by JorreFog and community contributors.
- [BananaOS RG DS Korean edition](https://github.com/dj5927/BananaLinux) — shared UI, localization and application-layer base.
- [ROCKNIX](https://github.com/ROCKNIX/distribution) / [ROCKNIXDS](https://github.com/JorreFog/ROCKNIXDS) — hardware-related source and UI donors.
- [Armada](https://github.com/armada-os/armada) — reference project for SM7750 support research.
- [Peel 3DS](https://github.com/ievy3/Peel) and other emulator projects — thanks to their original authors and contributors.

BananaOS's own MIT-licensed code retains the original [MIT license](LICENSE). Linux, emulators, external libraries, fonts, artwork and other components retain their own copyrights, conditions and notices. See [THIRD_PARTY.md](THIRD_PARTY.md) and the corresponding component licenses. Some components carry non-commercial or other restrictions. The MIT license applies only to the components released under it. This project does not grant rights to game ROMs or BIOS files.

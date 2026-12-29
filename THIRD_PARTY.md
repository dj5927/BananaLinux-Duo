# License and source attribution / 라이선스 및 출처

**English · 한국어**

## Scope of this repository

BananaOS Duo is derived from the BananaOS RG DS Korean edition. The original JorreFog and Banana contributors' [MIT notice](LICENSE) remains intact and applies to code licensed under MIT. It does not replace the individual terms of the Linux kernel, drivers, emulators, libraries, fonts, artwork or other components. Keep all original copyright, attribution and license texts. Genesis Plus GX, PicoDrive and Snes9x retain their non-commercial terms. See the [component inventory and pinned sources](docs/PUBLIC-PREVIEW-COMPONENTS.md).

The default branch is an owner-independent **source preview** with 14 candidate Libretro recipes. The historical RG DS donor descriptions below (including references to bundled software and images) are retained for provenance; they are not a list of what is shipped in a Duo Lite release. No vendor/owner firmware, BIOS, ROM, proprietary emulator payload, private history or OTA payload is in this source-preview profile. The [public-source build profile](docs/DUOLITE-PUBLIC-SOURCE-CANDIDATE.md) remains incomplete; existing build restrictions are unchanged.

For a published Duo Lite beta, use the corresponding [release](https://github.com/dj5927/BananaLinux-Duo/releases), tag and component-specific license notices / corresponding sources identified by that release. For example, the [Beta 59 release](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.42-beta59) identifies its modified 3DS source archive and reproduction instructions. This page does not assert that the historical donor inventory covers every binary in every release or that the release contents are licensed under MIT as a whole.

## 적용 범위

원본 BananaOS의 MIT 고지와 각 구성 요소의 저작권·라이선스는 그대로 유지합니다. 커널과 외부 에뮬레이터, 글꼴, 이미지 등은 각자의 라이선스를 따르며, 일부 코어에는 비상업 이용 조건이 적용됩니다. 기본 브랜치의 공개 소스 후보 구성과 실제 베타 배포판을 구분하고, 해당 배포판의 릴리즈·소스·고지를 함께 확인하세요.

## Project references / 주요 출처

| Project | Role / 역할 |
| --- | --- |
| [BananaLinux](https://github.com/Bananalinux/BananaLinux) | Original BananaOS (JorreFog and contributors) |
| [BananaOS RG DS Korean edition](https://github.com/dj5927/BananaLinux) | Shared application layer and Korean localization |
| [ROCKNIX](https://github.com/ROCKNIX/distribution) | Hardware, kernel and device source donors; exact pins in board provenance |
| [ROCKNIXDS](https://github.com/JorreFog/ROCKNIXDS) | UI engine and related assets; original notices retained |
| [Armada](https://github.com/armada-os/armada) | SM7750 hardware research reference, not an assertion that its entire OS is included |
| [Peel 3DS](https://github.com/ievy3/Peel) | 3DS project; release-specific changes and notices are documented separately |

# Third-party parts

Banana's own code (ui/src, system/, buildroot/package, tools/) is under the MIT license in LICENSE. It also carries:

The explicitly SPDX-tagged `system/bananad/sleep-tree.h` is GPL-2.0-or-later and is included by bananad.c; its distinct license remains in force. The local package preserves the root MIT notice and verbatim GPLv2 text in its own source directory. No claim of linked binary redistribution clearance is made.

| What | Where | From | License |
|---|---|---|---|
| ROCKNIXDS Pixel's engine (RndsRaster, RndsUI) and its theme assets (icons, sounds, Pixelify Sans) | ui/rnds, ui/assets/rnds | [ROCKNIXDS](https://github.com/JorreFog/ROCKNIXDS), imported by tools/import-rnds.sh | MIT; Pixelify Sans: SIL OFL 1.1 (fonts/OFL.txt), modified for Banana: Cyrillic О and П mapped to its O and Π glyphs (it had no others for them); console icons: BenJelter's Console Icon Pack (see systems.cfg) |
| M PLUS Rounded 1c Medium, the Store's typeface in its 3DS and DSi styles | buildroot/patches/rocknixds-store/0007 (src/nfont_data.h) | [google/fonts](https://github.com/google/fonts/tree/main/ofl/mplusrounded1c), baked by the patch's tools/make-nfont.py | SIL OFL 1.1 (src/OFL-MPLUSRounded.txt in the patch) |
| Inter (the Carts theme's typeface) | ui/assets/banana/fonts | [rsms/inter](https://github.com/rsms/inter) v4.1 | SIL OFL 1.1 (fonts/Inter-LICENSE.txt) |
| The Glass themes' console icons (Canvas's system icons, trimmed and resized to 192 px PNGs; the others in that folder are Banana's own drawings) | system/rootfs/usr/share/banana/themes/glass/icons (nds, gba, gbc, gb, nes, snes, megadrive, psx, n64, gameandwatch, psp, arcade, neogeo, cps1, cps2, cps3, ports, pico-8) | [Canvas](https://github.com/Siddy212/canvas-es) by Siddy212, _inc/systems/carousel-icons-icons | CC0 1.0 |
| The Plaza themes' system icons: RetroArch's monochrome system shapes, cleaned to plain white shapes (tools/plaza-theme/ra) and drawn on Plaza's coloured tiles (tools/plaza-theme/make.py) | system/rootfs/usr/share/banana/themes/plaza/icons (all but storeapps, rocknixdsstore, activity, favorites, recently-played, search, together, files, downloads: Banana's own), tools/plaza-theme/ra | [libretro/retroarch-assets](https://github.com/libretro/retroarch-assets) src/xmb/monochrome | CC BY 4.0 (credited in Settings > System > Credits) |
| Nunito (the Plaza themes' typeface), its variable font made into four static weights and cut to Latin | system/rootfs/usr/share/banana/themes/plaza/fonts | [googlefonts/nunito](https://github.com/googlefonts/nunito) (Google Fonts' ofl/nunito) | SIL OFL 1.1 (fonts/OFL.txt) |
| Fusion Pixel Font 12px, proportional, zh_hans (the CJK characters of the menu's languages), unmodified | ui/assets/rnds/fonts/fusion-pixel-12px-proportional-zh_hans.ttf | [TakWolf/fusion-pixel-font](https://github.com/TakWolf/fusion-pixel-font) 2026.10.16 | SIL OFL 1.1 (fonts/fusion-pixel-licenses/: its own, and those of Ark Pixel Font, Cubic 11 and Galmuri, which it merges) |
| The Simplified Chinese translation | ui/assets/lang/zh-cn.tsv | by Majirefy | given to BananaOS by its translator |
| The Russian translation | ui/assets/lang/ru.tsv | by Vladislav (LVD) and Ruslan (Nestrahoff) | given to BananaOS by its translator |
| The Italian translation | ui/assets/lang/it.tsv | by Olympicus | given to BananaOS by its translator |
| The Finnish translation | ui/assets/lang/fi.tsv | by HANHITSI | given to BananaOS by its translator |
| The Spanish translation | ui/assets/lang/es.tsv | by Pixelado Dev | given to BananaOS by its translator |
| The BananaUI banana mark (redrawn as pixel art by tools/make-pixel-banana.py) | ui/assets/banana, the logo and boot animation | [JorreFog/helios](https://github.com/JorreFog/helios) app/src/main/res/drawable-nodpi/banana_mark.png | the same author's |
| DraStic settings and button map for the RG DS | buildroot/board/rgds/drastic.cfg | ROCKNIX drastic-sa (config/RK3566/drastic.cfg.rgds) | GPL-2.0 (ROCKNIX) |
| stb_image, stb_image_write | ui/third_party | [nothings/stb](https://github.com/nothings/stb) | public domain / MIT |
| rcheevos' rhash (identifies a game's file for the Achievements page), unmodified, only the hashing parts | ui/third_party/rcheevos | [RetroAchievements/rcheevos](https://github.com/RetroAchievements/rcheevos) v12.5.0 | MIT (rcheevos/LICENSE); its md5.c: zlib-style licence (L. Peter Deutsch, Aladdin Enterprises, in the file); its aes.c: tiny-AES-c, the Unlicense |
| Kernel patches, RG DS and RG DS Plus device trees, kernel config, U-Boot patches | buildroot/board/rgds | [ROCKNIX](https://github.com/ROCKNIX/distribution), pinned in board/rgds/ROCKNIX | GPL-2.0 |
| Duo Lite PMI632 fuel-gauge kernel follow-up | buildroot/board/duolite/linux-patches/4-0082-power-supply-pmi632-disclose-unobserved-suspend-gap.patch | [Linux v7.3.5 qcom_smbx.c](https://github.com/gregkh/linux/blob/v7.3.5/drivers/power/supply/qcom_smbx.c) (Linux Foundation, Linaro/Casey Connolly), after [ROCKNIX SM6115 0075](https://github.com/ROCKNIX/distribution/blob/21d9dc6759cc3016c2e2e7244574c0e6a5a6bcd8/projects/ROCKNIX/devices/SM6115/patches/linux/0075-power-supply-qcom_smbx-add-pmi632-support.patch) (Noxwell; upstream Fairphone 3 import credits retained) | GPL-2.0-only, original kernel source notice preserved; [GPL-2.0 text](system/bananad/COPYING.GPL-2.0) |
| Generic DSI panel driver | buildroot/board/rgds/kernel/panel-generic-dsi.c | ROCKNIX (stolen/overlay_server) | GPL-2.0 |
| ROCKNIX joypad driver | buildroot/board/rgds/kernel/rocknix-* | [hackbar/rocknix-joypad](https://github.com/hackbar/rocknix-joypad) | GPL-2.0-or-later |
| RK3568 TF-A (BL31) | buildroot/board/rgds/rkbin | [rockchip-linux/rkbin](https://github.com/rockchip-linux/rkbin) | Rockchip's binary license (rkbin/LICENSE) |
| Nintendo DS cheat files (Action Replay codes, for BananaDS) | buildroot/package/libretro-cheats-nds (tarball) | [libretro/libretro-database](https://github.com/libretro/libretro-database) cht/Nintendo - Nintendo DS at 12c21cf | CC BY-SA 4.0 |

Bshare (`ui/src/bshare.cpp`, `ui/src/settings_bshare.cpp`) is Banana's own code: it speaks the open protocol of
[LocalSend](https://localsend.org), the free and open-source app by Tien Do Nam and its contributors, as documented in
[localsend/protocol](https://github.com/localsend/protocol), so that LocalSend's apps and the handheld can send each
other files. No LocalSend code, name or logo is included; Bshare's icon is Banana's own pixel drawing of the common
share symbol.

RetroArch's joypad map for the RG DS (`buildroot/package/retroarch/retrogame_joypad.cfg`) is ROCKNIX's (GPL-2.0).

BananaNES (the NES core: a fork of libretro-fceumm by CaH4e3 and the FCEUmm / libretro developers, GPL-2.0, with BananaOS' optimisations; its repo keeps the upstream history, licence and Authors file) is built from its own repo (buildroot/package/libretro-banananes).

Downloaded at build time, not kept here: RetroArch (GPL-3.0) and its cores (gpSP, Gambatte, FCEUmm, PCSX ReARMed and
Mupen64Plus-Next: GPL-2.0; mGBA: MPL-2.0; libretro's GLSL shaders: this public clean rootfs selects only 15 explicitly licensed standalone GPL-2.0+, MIT or public-domain shaders, preserves their exact source notices, and supplies newly authored local presets; the unreviewed full upstream bundle is excluded; RGUI's bitmap fonts from libretro/retroarch-assets rgui/font (CC BY 4.0; the Chinese/Japanese ones from PixelMPlus, free licence; the Korean one Galmuri, SIL OFL 1.1); Snes9x and PicoDrive: non-commercial licences), MAME 0.289 built with only its Game & Watch driver (mame-gnw: GPL-2.0+; Banana's patches to it in buildroot/patches/mame-gnw under the same licence), libudev-zero (ISC), for Files' servers libsmb2 (LGPL-2.1+), libssh2 (BSD-3-Clause), libcurl (curl) and 7-Zip's 7zz (LGPL-2.1+ with the unRAR restriction for its RAR codecs; BSD for its LZFSE, Zstandard and xxHash parts, see its DOC/License.txt), Linux, U-Boot, Buildroot and its packages, SuperDrastic (MIT) and DraStic
(proprietary freeware by Exophase, the build ROCKNIX packages; not redistributed by this repository).

Optional core choices include [Nestopia UE](https://github.com/libretro/nestopia) and
[Mesen](https://github.com/libretro/Mesen) for NES, and [Genesis Plus GX](https://github.com/libretro/Genesis-Plus-GX)
for Mega Drive. Genesis Plus GX is non-commercial and its upstream license notices must be kept.
The corresponding sources, licenses and build parameters are pinned under `buildroot/package/libretro-*`.

The additional libretro system cores use [Beetle PCE Fast](https://github.com/libretro/beetle-pce-fast-libretro),
[Beetle WonderSwan](https://github.com/libretro/beetle-wswan-libretro) and [Beetle NeoPop](https://github.com/libretro/beetle-ngp-libretro)
(GPL-2.0; see each COPYING), plus [blueMSX](https://github.com/libretro/blueMSX-libretro) (BSD-like and GPL components;
see license.txt). Only the BSD-licensed C-BIOS and media databases ship from the blueMSX machine data.
Our Buildroot recipes pin the corresponding source in `buildroot/package/libretro-{beetle-pce-fast,beetle-wswan,beetle-ngp,bluemsx}`.

## Pocket Native (3DS_NATIVE)

Legacy compiled game folders use Pocket Native 0.6.5 with the BananaOS Korean frontend
(upstream commit `39b1661cfc82b41a9ce2635dbde834823c7930ec`, MIT).
The runtime archive is pinned by `buildroot/package/banana-native3ds`.
The frontend patches, build recipe and font assets are documented in `system/native3ds`;
the [complete corresponding source archive](https://github.com/dj5927/BananaLinux/releases/download/v0.5.3.6.56/banana-native3ds-0.5.3.6.56-sources.tar.gz)
and license notices are available. No games, console system data or official logo assets are included.

DSCore is GPL-3.0-or-later; the pinned [RG DS Core source](https://github.com/kleinrein/rgds-core/tree/a9691b9e4408518594adfe07211cd716f000f9b6/dscore) and the BananaOS changes in buildroot/package/banana-dscore are its corresponding source inputs. No BIOS dump is packaged.

**DOSBox Pure** is built as a libretro core from the pinned source in
[libretro/dosbox-pure](https://github.com/libretro/dosbox-pure) (GPL-2.0-or-later).
The AArch64 Buildroot recipe follows [RG DS Core](https://github.com/kleinrein/rgds-core).
No DOS software or firmware is bundled with the core.

**ScummVM (standalone)** is [ScummVM 2.9.1](https://www.scummvm.org/downloads/) (GPL-3.0-or-later).
The original source archive, its hash, and BananaOS SDL input/control patch are referenced by
`buildroot/package/banana-scummvm`. Engine data, GUI themes and font/format notices come from
that release; no adventure game files are distributed.
Pocket Native 0.6.1 (both images: `buildroot/package/pocket-native`, for compiled kit launchers; MIT, by whovian64 and fearkov, with the
third-party licences its build lists in THIRD_PARTY_LICENSES.txt) is downloaded as a prebuilt zip made by
`tools/pocket-native/make-runtime.sh` from its release tag; it holds no game code or data. PokeDaisy (GPL-3.0) is not
in the image: the Store downloads its release from pokedaisy.com.

### DuckStation SA

The bundled standalone NoGUI build is the legacy GPLv3 DuckStation build
carried forward unchanged from the BananaOS v0.5.3.6.105 images; the runtime
directory also contains its license and resource notices.
[Modified DuckStation source](https://github.com/dj5927/BananaLinux/releases/download/v0.5.3.6.27/banana-duckstation-0.5.3.6.27-sources.tar.gz)
and [Banana SA integration overlays](https://github.com/dj5927/BananaLinux/releases/download/v0.5.3.6.31/banana-sa-quick-0.5.3.6.31-sources.tar.gz)
are available separately. The repository's `system/duckstation` directory
contains build instructions and the Banana-specific changes.

Randomizer uses Pixelify Sans glyphs (SIL OFL 1.1) and stb_image (public domain / MIT); see store/apps/randomizer/README.md.


## Public-source candidate UI provenance and notices (source only)

The original MIT notice for Banana and the exact donor ROCKNIXDS license remain separate. For the ROCKNIXDS Pixel assets and engine pin `8b8f72cd70f0d198612ea8e6651fae71664aa97b`, preserve [the full upstream MIT notice, including its exclusions](ui/assets/rnds/licenses/ROCKNIXDS-LICENSE.txt). This does not grant rights to unlicensed upstream overlay parts or third-party assets.

- The current 64x64 system and interface icon replacement set is the exact original-public Banana source contribution [4339e9d](https://github.com/JorreFog/BananaLinux/commit/4339e9da611d22efd1aa28c061229a99e74139f7). Retain historical BenJelter attribution for the older 32x32 donor pack; these current replacement blobs are not those old originals. Do not re-add or redistribute the old pack without an explicit license. Current exact replacement candidates still require final asset-rights review.
- The RetroArch app icon is a cropped and resized copy of its own `media/icons/playstore/icon.png`, under GPL-3.0 as credited in [original incorporation 513322f](https://github.com/JorreFog/BananaLinux/commit/513322f553f862ca9a0b1c4c39aee91d72cd35c4). Retain [the complete GPL-3.0 notice](ui/assets/rnds/licenses/RetroArch-icon-COPYING.txt) and source attribution.
- The PortMaster app icon is cropped from its release's TrimUI icon, as credited in [original incorporation 4bd257b](https://github.com/JorreFog/BananaLinux/commit/4bd257bfce657821c30ac97736f88d789d26ef05). Retain [PortMaster's complete MIT notice](ui/assets/rnds/licenses/PortMaster-icon-LICENSE.txt).
- Splore's shipped fallback is Banana's original globe/magnifier icon, not a proprietary PICO-8 asset. Do not package the original PICO-8 icon from an owner's copy.
- For the optional Glass console shapes and Plaza console shapes retain [Canvas CC0](ui/assets/rnds/licenses/Canvas-icons-LICENSE.txt) and [RetroArch assets CC BY 4.0](ui/assets/rnds/licenses/RetroArch-assets-COPYING.txt), their source references and transformation attribution. Glass photo origins remain unresolved; the first public-source profile omits those photos and both optional Glass variants.
- The PokeDaisy Store icon is omitted from the first public-source profile pending asset-specific redistribution provenance; the inactive emulator package is not enabled.
- The actual Inter font files report Version 4.001/git-9221beed3 in their name tables; preserve this exact provenance and full OFL notice instead of relying only on the release-family label v4.1. Activity and Randomizer's baked font and logo headers are source-derived and keep their generators and corresponding OFL/author notices.
- German: POTTomy (translation file header); Brazilian Portuguese: marlupatrocinio; Traditional Chinese: Majirefy and Zhimiao (original project's credits and file headers). Korean: Korean localization contributors (current file header). Retain all already listed translators and four-field source tables.

No owner firmware, saved games, proprietary emulator payload, private logs/history or OTA artifact is licensed by this notice.

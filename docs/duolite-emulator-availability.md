# Lite stock emulator availability and card merge

The common RG DS .41 registry defines 41 sections. The verified Lite alpha3
image (run 51356086458, identical A/B root SHA-256
`368561fa9620a2e83708ee7bc25c43196a2450bc31891b898207bd4ae309de9f`)
has 12: six game systems (GB, GBC, GBA, NES, SNES, Mega Drive), plus Activity,
Bshare, Files, Ports, Randomizer and RetroArch. The eight actual AArch64
libretro modules are BananaNES, FCEUmm, Gambatte, Genesis Plus GX, gpSP,
mGBA, PicoDrive and Snes9x. There are no stock core .info metadata files;
the installed RetroArch lists actual image core files independently.

It does not ship a standalone gaming engine. In particular the Peel 3DS
launcher and Apps tile wrapper are present but its offline ZIP, frontend,
Azahar shared libraries and runtime resource tree are absent. Lizahar
config/fonts and NanoDS defaults/catalog are assets, not a binary. Other
dormant launchers include BananaDS, SuperDrastic, retired DSCore, NanoDS,
Pocket Native/standard 3DS, EasyRPG/MKXP, DuckStation, EasyPSP, EasyCast,
Saturn, ScummVM, Game & Watch MAME and standalone Kyuhachi. Stock PSX, N64,
FBNeo, PC-98 and other missing libretro shelves require deliberately packaged
and hardware-qualified modules, not a menu toggle. Nothing in this change
activates any package, emulator or downloader.

The qualifier now also accepts the shipped AArch64 executable `/bin/bash`
(the shared Store app launcher calls Bash through PATH). Running the
corrected qualifier over the real alpha3 files adds only the generic Apps
section (13 sections total, 28 withheld). That section lets installed Store
apps appear; it does not install Peel or make a launcher wrapper executable
as an engine.

Lite Settings reads the immutable admitted registry before listing stock
global, button and game-specific choices. The board build emits the omitted
common IDs as a separate image-owned merge list, so an old card override
cannot revive one of those deliberately withheld Stock systems. The card
file is not modified, independently named custom systems are preserved,
and RG DS/RG DS+ don't get the Lite filter. Future standalone inclusion
requires explicit package, license, display, input and asset qualification
before its rows are advertised. Firmware/user-game/BIOS files are not
added here.

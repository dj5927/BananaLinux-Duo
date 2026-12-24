# Lite first-boot/upgrade ROM folders and compatible saves

The exact Lite rcS calls data-layout every boot, after the validated external-SD
p4 mount and pending-settings restore. It now adds folders from both the
immutable admitted registry and the merged card registry. New stock systems
automatically get their default folders; custom relative folder names, including
underscore/hyphen, remain available. Absolute app paths, withheld systems,
traversal, symlinks and conflicting files cannot create directories outside
the card's ROM tree. No folders/files are deleted or converted.

Current beta enables 12 libretro libraries. For verified uncompressed cartridge
ROMs, Lite defaults to its previously opt-in SHA256/title-ownership raw grouping:

- NES: BananaNES and FCEUmm, shared saves/nes. Their exact pinned upstream
  src/drivers/libretro/libretro.c blobs b5afcd82e254ee5ca5836fefd0a1d6fec18237b8
  and e9f52473248974a9ea527c60c47a47dc75a61bba have matching SAVE_RAM
  pointer/length functions for iNES battery cartridges (no archive/FDS claim).
- GB/GBC: Gambatte (separate console folders); SNES: Snes9x; PC Engine cartridge:
  Beetle PCE Fast (direct raw SAVE_RAM); WonderSwan and Color: Beetle WSwan
  (EEPROM/SRAM API); Neo Geo Pocket and Color: Beetle NeoPop's own native
  .flash file via GET_SAVE_DIRECTORY. NeoPop does not expose SAVE_RAM, so
  .flash is retained, not treated as convertible SRAM.
- Mega Drive: existing PicoDrive path stays saves/megadrive. Genesis Plus GX
  has no proven matching raw storage contract and gets its own
  saves/megadrive/genesis_plus_gx path/ownership. Unverified alternate
  archive, legacy-ambiguous or paired use refuses rather than falling onto
  another core's file.
- GBA: gpSP and patched mGBA retain saves/gba, their compatible padded
  128 KiB format. New Lite runs do not copy a guessed flat/core-folder
  file. A previously canonical raw save is kept; ambiguous legacy files
  require explicit verified import by the owner.
- PS1: existing validated first-slot raw 128 KiB path and private core
  states remain. A fixed late launcher variable and profile-directory check
  prevent the button mapping's command from being mistaken for the core.
- NDS: existing verified native raw ownership and the separate sanctioned
  BananaDS/DraStic conversion are untouched. This is not activation of NDS.

Libretro save states use states/<system>/<core>/<frontend> for Lite's new
default routes (PS1 retains its existing core-only path). No old flat states
are migrated or deleted. RetroArch protects shared SRAM from loading a state
and journals its temporary state paths; BananaFront uses its own private
state directory and game-id receipt for sleep resume. Valid prior native game
saves keep their established legacy route only when safe; no newest-file
migration or replacement. Custom/paired profiles, unknown archive members,
multi-file or large PC Engine CD images and unproven future core raw formats
are not represented as newly qualified interoperability. Retain old paths
and validate before expanding; no destructive automatic import.

All changes are Lite-only. SM7750 Duo and Duo Lite Plus do not have a qualified
writable external-SD data partition; do not copy the Lite GPT p4 or data-layout
boot assumption. Existing RG DS/Plus launcher and legacy behavior is retained.
Source/fixture tests exercise actual launch scripts with stub emulators,
not real gameplay, physical SD or a public release.

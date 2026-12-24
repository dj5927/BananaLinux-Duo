# Duo Lite NDS: BananaDS / SuperDrastic source qualification

Requested target: the original two NDS engines, with their existing menus,
no NanoDS/DSCore default additions. No current Lite NDS engine is admitted.

## Exact source and rights

Official ROCKNIX next
[26aa6ba077cbb165e1d03605128f35fbf6751c48](https://github.com/ROCKNIX/distribution/tree/26aa6ba077cbb165e1d03605128f35fbf6751c48)
drastic-sa recipe: version 1.0 (package version), proprietary, archive
drastic.tar.gz SHA256 b7bbeb7493bcc355619880c0929cf2709e264f0785ab709a9c305e73b1199b30,
matching the RG DS recipe exactly. The recipe selects drastic_aarch64,
compiles an open SDL2 hook libdrastouch.c, and has a SM6115
drastic.cfg.duolite. It installs the binary payload at build time despite
its older descriptive sentence. Its runtime shell uses gptokeyb and
LD_PRELOAD and removes/replaces /storage/.config/drastic/backup and
savestates links. Do NOT reuse that destructive migration. The project
includes licenses/DRASTIC.pdf (the author describes a semi-closed port
and requested no redistribution); it is not an affirmative new grant.
Our existing DRASTIC_REDISTRIBUTE=NO confirms this boundary.
No proprietary binary was fetched. Keep it outside public source/image/OTA
or packaging until an exact authorized distribution grant. Owner-local
legitimately obtained executable testing is separate, not an app download
workaround or boot-time installer.

Our existing wrapper SuperDrastic (MIT, per-file notices in THIRD_PARTY.md)
source 38ddea84c8326b3ef298afa0307957fb971e5e39,
VERSION 0.5.0-beta.1-banana.2. Its own source notices explain it does not
contain the closed DraStic binary (the native input code identifies r2.5.2.2
AArch64; no independently inspected binary version). Inspect shader and
third-party notices individually for any public package. Keep original
DraStic/SuperDrastic UI and shoulder hotkeys.

BananaDS source (GPL-3.0+)
b735f96b3acf8bfaba12004c7a7d53a3e95d5355, melonDS core
906e9ebb27da8c6a715cd7abab4abfe8a8d29427, Buildroot recipe already selects
A73, no PGO for Duo Lite, native KMS+ALSA, melonds JIT, and separately fetched
source patch series. No proprietary DraStic dependency. This is the first
real NDS candidate. Preserve original settings and in-game menu. BananaDS
handles NTR+DSi, SuperDrastic only NTR. Require source-build ELF checks,
native display and input, not merely availability of a launcher.

## Why the two existing engines cannot be enabled as-is

Source audit reproduces actual incompatibility. BananaDS find_panels
accepts only one connector type, picks two DSI connectors, requires equal
physical mode dimensions, then uses one W/H and buffer geometry for both.
It tries opening card0...7 and taking DRM master, may continue after a
master error. SuperDrastic open_card also searches two connected DSI
outputs, defaults to card0, its constructor takes master, labels connectors
as DSI, and uses broad other-plane disable. Its old touch path assumes
direct panel pixels (fe5e0000.i2c) and treats another touch device as top.
External DSI-1, DP-1, TOP_ROTATION, GPU_FIT environment variables in Lite
hardware.env are not sufficient to fix these source paths.

Duo Lite needs two *native* output geometries: DSI-1 1080x1920 electrical
at 270-degree mounted rotation (1920x1080 logical), DP-1 1280x960
unrotated. DS images are 256x192, so upper target letterboxes to 1440x1080
with 240 logical pixels at each side, lower fills 1280x960. Distinct stride
and dimensions, no borrowed RGDS VOP2/RGA assumptions. Explicit lower
touch path 4c80000.i2c, explicit upper 4a88000.i2c only while screens swap;
ignore foreign digitizers, out-of-viewport points and no accidental
cross-screen stylus. Preserve old emulator menu touch contracts.

The new dormant header and test use existing production scanout/touch
geometry helpers to render asymmetric real-size framebuffers with padded
pitch and exact corner/letterbox checks on both displays. Inverse stylus
mapping, swap routing, bad identity/duplicate object fixtures pass. The
typed object inventory check is synthetic policy, not DRM enumeration,
lease grant or native runtime. Next wire both engines to a verified
owner-controlled dual lease (exact two connectors/CRTCs/primary planes,
not a single RA lease or a broad DRM master) and per-panel presentation.
Validate only leased objects and no other-plane teardown, atomic pair
scheduling while allowing independent panel refresh, clean quit/crash/
suspend/restore. No modesetting or GPU/native engine tested here.
SuperDrastic additionally needs the proprietary engine's legal and
exact SDL2 binary interface/ABI, then reuse the same owner/display adapter,
not a stack of simultaneous preload hooks. The package remains disabled.

## Saves, game selection and scope

Keep unchanged existing run-nds, run-bananads, run-drastic,
nds-saves, nds-save-share.py and nds-zip.py. Shared raw
/data/saves/nds/<game>.sav and /data/drastic/backup/<game>.dsv sync retains
newer valid raw bytes, strips only validated DeSmuME footer, preserves
backup and timestamp; no shared engine states (BananaDS .mst and DraStic
.dss remain separate). CP949 ZIP member access is by ZipInfo, not extracting
untrusted names into host paths; DSi forced to BananaDS. Owner table/
ambiguity policy remains unchanged. After both packages actually qualify,
expose just the two explicitly selected Lite options, preserving other
boards' existing selector/preferences. Do not globally remove NanoDS,
migrate user settings or delete any save. No engine shown until validated.

Host and actual ARM64 Bootlin/QEMU ROM-free geometry test passed.
Existing exact baseline Unicode/archive tests and raw-save atomic/write
fixtures passed; raw save ownership unittest 19/19 passed. Existing
baseline nds-bananads-migration-test.py fails at NanoDS per-game choice
(it expects fallback to BananaDS despite exact run-nds retaining an
explicit available NanoDS). This is an existing semantic mismatch, not
introduced by this patch. Separate board-scoped two-choice policy must
resolve it without changing the original RGDS route.

No build, install, firmware, active config, release or live device action.

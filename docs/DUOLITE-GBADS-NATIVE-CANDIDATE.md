# Native GBA DS on Duo Lite (compile qualification only)

## Source, dependencies and menu

RG DS Store already pins kyannon/gba-ds v1.9.1,
commit 2b7130a3b9499c699ca67a2714766ed409339a89 (GPLv3).
Official v1.9.5 (44b99292922c226722a32a2144c7ffab62c83d6d) is newer, but
this first candidate deliberately matches the existing RG DS menu, save logic
and game-profile expectations. No new menu or replacement with RetroArch.
The source build pins the donor's exact mGBA 143adf5aa2a60c6036810b0cd72445e13d74b0e6
(tree 4deba8eec262babd7e7f43c1b02d7e78fe1b5f9e), private static build,
using the donor's documented stock option (MGBA_PATCHES=0); performance
of its optional speed patch set is not claimed. This is not the installed
libretro mGBA. Use target Buildroot compiler and existing patched SDL2,
never the donor toolchain download or release binary. The app's Makefile
links its in-tree rcheevos, libwebp, rzstd and Wayland protocol, so exact
corresponding source, individual assets and licenses need review before
redistribution. No extra asset, cheat DB, ROM, BIOS or runtime downloads.

The optional `BR2_PACKAGE_BANANA_GBADS` is absent by default and cannot be
selected on RG DS. Neither package installs any target files. The source
candidate's main entry refuses all runtime commands except `--version`,
before trace, SDL, configuration, ROM, state or service initialization.
The full AArch64 target binary has not been built. No native runtime or
game registry entry is added. An accidental direct launch of the source
candidate cannot fall through to the unsafe full-device path. Existing
Store apps remain unchanged by these compile-only packages; the existing
run-gbads stock fallback must be specifically excluded by the future Lite
admission/selector even if someone manually installs the Store zip.

## Exact owner mismatch (not solved by copying the RG DS launcher)

* v1.9.1 `dist/launch.sh` Banana branch chooses SDL KMSDRM, top default
  DSI-2, creates two SDL displays, may remove the panel-off marker and
  directly write the backlight. It also may pass account secrets and
  invokes its own updater. None is an acceptable Lite owner path.
* `src/drmlease.c` is a Wayland wp_drm_lease_device_v1 client for Armada's
  AYN Thor: the compositor owns top and the app requests lower. The
  code accepts the first offered panel on auto and probes a single lease.
  Banana's native owner instead retains bottom, passes an inherited
  upper DSI-1 fd, and requires rotated software output. Do not request a
  new lease or open a second card/DRM master, or infer that missing Wayland
  is a reason to fall back to full device ownership.
* Existing Lite SDL2 0003-banana-single-rotated-panel.patch only admits the
  top 270-degree DSI-1 lease. Native top candidate can build with that SDL2,
  but lower DP-1 needs an owner-mediated bounded frame/touch channel,
  not another SDL display. A separate source revision must qualify both
  surfaces, native map UI, touch coordinate mapping, exact pad and global
  Nintendo layout; the existing FBNeo lower transport is source reference
  only and not a generic channel available to GBADS. No bottom direct ioctl.
* Preserve GBADS's own pause/settings/menu and release/close state, not QH
  menu rewrite. Hand off exclusive PCM only after verified Banana menu
  release, close SDL audio and save flush before home; disable stock
  brightness writes and updater in the eventual candidate.

## Actual raw save behavior and prerequisites

The official launcher already passes `--save-dir=/data/saves/gba
--save-ext=srm --save-from=/data/saves` if defaults are used.
The correct Lite raw location is /data/saves/gba/<unique basename>.srm.
However upstream paths.c auto-imports a legacy flat file when absent,
may overwrite a canonical SRAM with a newer flat .sav (after backup),
and copies alternate ext/beside-ROM files. It also renames old states and
can share RetroArch state paths. This conflicts with current Lite
ownership/no-automatic-migration rules. Exact patched candidate's
`game_paths` retains the ordinary naming logic but returns before all
these migration/state-sharing branches; native state naming stays private.
RG DS unaffected (macro only in this separate package). Tests exercise
actual extracted upstream function, not a newly invented implementation.

Future launch must derive ROM folder from the admitted GBA registry and
verify current ROM identity, unique basename, exact canonical scoped save
owner and path against raw-console-saves.py; no fallback on collision,
symlink, unavailable SD or unexpected byte length. Do not trust user
configuration or current HOME as a replacement. Upstream game browser
may open additional ROMs and per-game configs; native checks are needed
at every actual game admission, not just outer launch. Exact mGBA native
save file uses VFileOpen/async_save_open in emu.c and passes to core; actual
native-to-libretro two-way SRAM size/RTC and save flush still require
fixture and physical proof. Native open failure currently only warns:
reject before gameplay if canonical write/read fails. Patched-ROM variant
save path must remain distinct unless independently qualified.
Current raw compatibility set 512/8192/32768/65536/131072 bytes; a path
suffix alone does not prove format. Save states remain GBADS-only.
Never import/copy/rename existing files by default.

## Evidence

* Official exact tag and mGBA API pin verified. Actual Buildroot 2026.02.3
  default Lite off; opt-in Lite selects both packages; RG DS cannot
  select. Real make show-depends resolves SDL2, private mGBA and tools.
* Exact official source patch applies cleanly. Host and AArch64 QEMU
  compiled/running tests of actual game_paths body (with real Config and
  GamePaths headers) and early main guard pass: newer legacy preserved,
  canonical unmodified, missing canonical not recreated from legacy,
  other extension/beside-ROM not copied, states unmoved, RA state lookup
  not called, version works, ordinary invocation refused before SDL.
* Full mGBA/GBADS build/link, actual game/dual-display/touch/pad/audio/save
  and source asset license verification remain separate. Do not advertise
  playable or distribute this candidate as runtime.

# Legacy DuckStation explicit private owner-test (not admission)

Exact source bfa792ddbff11c102521124f235ccb310cac6e6a, existing RG DS
GPL-selected patch, exact legacy Duo portrait refusal, private-install
early refusal. Apply owner-test-sdl2-gles.diff only to that exact
prior-patched installed candidate and compile changed context, nogui,
VTY and OpenGL host display objects with BANANA_DUCK_OWNER_TEST=1.
Ordinary package still refuses startup; existing old GBM DRMDisplay
Initialize remains refused. No current restricted AppImage or donor blob.

The private display context uses the existing exact Lite SDL2 offscreen
GLES pbuffer with inherited top-only three-object lease validation
and 1920x1080 logical to 1080x1920 portrait 270-degree readback.
Require shared strict SDL2 owner-test flip patch as documented in
DUOLITE-GBADS-OWNER-TEST. Native actual VTY mode must be verified current,
no GLES fallback to old GBM or DRM master, no extra connector,
no top overlay plane, no arbitrary window changes. READY is emitted after
system startup and at least one subsequent acknowledged frame; failed
presentation requests orderly exit, reports nonzero. Physical performance
and lifecycle remain unverified (readback costs CPU/GPU bandwidth).
SDL ALSA and existing immutable Retroid Nintendo mapping; lower parent
dashboard pause/resume, reset, quit, and witnessed quick commands via
existing command/response files. Not a native top settings menu or
production complete runtime.

In a separately reviewed immutable owner-local test image only:
 * test binary 0755 /usr/lib/banana/duckstation/owner-test/duckstation-nogui;
 * helper board/duolite/owner-test/run-duckstation-lite-test installed
   0755 /usr/libexec/banana/run-duckstation-lite-test;
 * existing immutable owner-local-test-only marker and new root-owned
   /etc/banana/duolite-duck-owner-test exact ASCII
   duolite-duck-owner-test-v1 plus LF, no update-enabled;
 * explicit per-game DuckStation SA (TEST) menu, not global or stock fallback.
 * resource directory beside binary: pinned source's Roboto-Regular.ttf,
   RobotoMono-Medium.ttf, fa-solid-900.ttf, fonts/LICENSE.txt,
   images/placeholder.png, gamecontrollerdb.txt exact original files only
   with applicable notices. No download, user game or BIOS supplied.
   Other built-in UI icons/database optional, and exact source resource
   rights remain to be reviewed before any public redistribution.

The dedicated supervisor prepares fixed settings and per-ROM test card/
states under /data/banana/owner-sa-test/duckstation, never the real
/data/saves/psx, no import or merge, no load of other engine state.
No shared save claim. Only uniquely identified local CHD/PBP or CUE with
strict local regular binary members; no archives, playlists or symlink
escapes in this initial test. Existing lawful owner BIOS folder is read
by the emulator; no BIOS copy, download, activation or inclusion in image.
No OTA/public installation/physical proof. Original inert binary remains.

Tests: zero-fuzz application against exact pinned source, actual AArch64
four objects and final linked executable, identical old interpreter/
NEEDED, no RPATH; nine disposable fixtures exercise isolated test cards,
no canonical modification, symlink/hardlink/incorrect card length,
duplicate title, safe CUE and path escape, unmarked host rejection.
Actual source resource metadata only, no asset payload staged.

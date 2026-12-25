# Private Duo Lite SA physical test candidate (not runtime qualification)

The exact seven-SA development seal is intentionally inert. A physical test
cannot happen while all game routes remain hidden. This separate **explicit
owner-local removable-SD test** adds three source-built engines for which an actual native inherited-lease
adapter already exists: BananaDS, EasyRPG and Kyuhachi X.
It is not a public stock registry, release, OTA, redistribution approval, or
physical/gameplay pass. Existing public source/rights/sealed verifier modes
are unchanged. No owner data, ROM, BIOS, downloadable asset, or game is
supplied by this test.

## Private composition and component delta

Use the usual independently reviewed exact seven-SA sealed root, current
kernel/DTB, and permitted owner firmware reconstruction. The ordinary
composer still produces the inert owner-local image by default. An explicit
additional `--sa-test-review` and `--approved-sa-test-review-sha256` bind
`owner-local-sa-test.py:expected_review()` to the clean root, exact source,
integrated lock, sealed receipt and existing private composition review.
Nothing changes in the old legal/sealed result, and no qualified marker is
manufactured. The test overlay changes only the normal nonbootable-to-owner
marker transition, adds separate test markers, appends exactly two TEST-labelled registry
rows and removes only those two stock IDs from the withheld list. Kyuhachi
X is additionally selectable explicitly under existing PC-98, without
changing the Kairo98 registry route or default.
The original PSP/PS2 GPU denial marker, all other rows, firmware, modules,
permissions, symlinks, xattrs and data stay exact. New root A/B image name
is `banana-duolite-owner-local-sa-test-beta3.img.gz`.

An optional separately reviewed component delta avoids recompiling the
whole immutable root. It requires the independently approved exact JSON
manifest SHA plus canonical local payload directory. Manifest fields are
`format=duolite-private-sa-component-delta-v2.1`, `scope=owner-local expendable SD physical test only; no runtime qualification, OTA or redistribution`,
`base_source`, `base_clean` (equal to the reviewed witness), and `components`
with the exact positive-listed existing paths in
`owner-local-sa-test.py:COMPONENTS`. Each row is `kind`, `source_commit`
(exact reviewed source branch), `before_sha256`, `after_sha256`, `bytes`,
and existing `mode` (decimal 420/493). No arbitrary path additions, deletes,
mode changes or binaries from a different board/source. New scripts must be
source text, the two actual target ELFs must be AArch64 and RPATH-free
with identical interpreter/direct NEEDED to the originals; original packed
file bytes, destination mode/uid/gid, all other inodes/attrs, and final
resquashed root are independently checked. The private test review binds
the new component-manifest digest, so an old approved seal/receipt never
authorizes altered executable bytes. The test result records reviewed
component delta, no runtime qualification, no OTA and no distribution.

## First physical tests

Use a disposable external SD with a fresh data partition; never write
internal Android/eMMC, and keep a copy of the old known-booting SD.
Copy only one lawfully owned DS cartridge image and one EasyRPG project
archive per test; don't copy your valuable saves, DSi/NAND or loose
projects. No network fetch. Do not import other emulators' saves on this
test image.

* BananaDS: TEST NDS shelf, source-built binary and six-object dual-display
  parent lease. Exact MSM connector, primary plane, two CRTC modes and
  touch identity must pass in engine. Stale per-game or global choices
  do not invoke another engine, and DSi is refused in first smoke test.
  Existing foreign DSV at expected paths refuses launch; no migration.
  The native save transaction/lock and raw generation safeguards remain.
  Test upper/lower orientation, stylus, screen swap, native menu, controller,
  audio/mic, explicit new test raw save, exit and return. No shader or
  companion claim. Keep logs, report any black screen or corruption, stop
  after first safety fault instead of repeatedly forcing launch.
* EasyRPG: TEST archive-only shelf, immutable distinct owner test session,
  exact source-built path. Existing parent opens checked top lease +
  command FIFO, passes exact upper/lower touch identities, verifies
  inherited descriptor via read-only BananaFront probe, SDL receives
  dummy/top-only ownership; lower menu remains parent controlled. The
  normal physical owner-qualified marker is never created. Archive-only
  test protects loose original project saves, uses existing archive save
  area on the fresh test card. Test game picture orientation, lower menu,
  controller/audio, pause/exit and archive save/load return.
* Kyuhachi X: select SA explicitly in the existing PC-98 system's emulator
  choice. The test-only marker enables the actual source-built native binary
  with its existing exact software SDL2 top lease. Parent lower keyboard/
  mouse command and response channels plus read-only upper probe are
  required; no donor SDL, whole-card fallback or forged qualification.
  Use a lawfully owned expendable uncompressed test disk. The native source
  makes a locked, separately identified writable disk copy under
  /data/banana/owner-sa-test/kyuhachi/disks and places new test state in
  /data/banana/owner-sa-test/kyuhachi/states. Refuse symlinked test directories.
  Original ROM, disk, Kairo98 save tree and prior Kyuhachi state are never
  mutated or migrated by this launcher. Test screen/keyboard/mouse/pad,
  sound, F menu, copy writes and clean exit. First test uses nearest/4:3
  software defaults, no imported profile or BIOS paths; restart requires a
  deliberate relaunch rather than an unbounded loop.
* Existing Kairo98 and PS1 rows/routes remain unchanged. Optional private
  component pair can repair actual PS1 RetroArch settings/audio behavior and PC-98/PCE
  launch storage validation without changing the public stock gate.

## Remaining engine-specific work

This test scope is not the final all-SA image. PPSSPP SDL3 and ARMSX2
SDL3 actual compiled candidates are mode 0644 and main denies runtime.
They also lack runtime resource installation, direct owner menus and
safe storage activation. Their actual pinned SDL3 KMSDRM enumerates all
connected card connectors, opens master and does not consume the existing
inherited lease. The menu can release its own DRM for full-screen games,
but deliberate private full-card diagnosis needs an explicit owner state,
exact DSI-1 connector/rotation selection, GLES-only initial route (no
card-wide Vulkan display fallback), bounded child cleanup/reacquisition,
isolated savedata/memory cards and exact positive-list reviewed assets.
PPSSPP and ARMS need new source-built test entrypoints, not chmod or patching
linked guards. Native PCSX2 assets are intentionally excluded in current
source/link-only CMake. PS2 BIOS supplied only by owner. SDL3 Vulkan/LSFG
qualification is separate. See `DUOLITE-GPU-SA-DEVELOPMENT.md`.

GBADS and DuckStation legacy
actual private ELF modes 0644 + compiled runtime guards cannot be made
testable by changing only the menu; need distinct source-built test lane
and their real lower-owner/GPU+save paths. Saturn Pirry and Dreamcast
Flycast2021 exact hosted compile witnesses are evidence-only, not binaries
in this sealed root; both deliberately refuse runtime. Need independent
source-built test payload/rights, native adapter/VMU/save guard and external
font/asset checks, no reuse of Debian auxiliary or donor binaries. Qt6 is
a separate source-built common runtime dependency (not a direct requirement
of these seven SDL/KMS candidates); do not copy externally compiled Qt
payload across model ABI. 3DS deferred. SM7750 Duo/Plus require independent
common target source build and model-specific display/audio/launch proof.

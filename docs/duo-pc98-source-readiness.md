# Duo PC-98 and compact native menus
The stock PC-98 choices for this port are **Kyuhachi X** (standalone) and
**Kairo98** (libretro); NP2Kai / Neko Project II kai is a different core.
The existing RG DS profile and user-defined other system IDs are untouched.

The retained Kairo98 recipe is `buildroot/package/libretro-kairo98`:
`system/kairo98/kairo98-banana-native-1.6.3-1.tar.gz` hash
`68ba33a88c67186584413c1afccb757a952226bbcdcc1bec8981429bc0cad656`.
The native upstream CMake target excludes Android artwork/app and builds GPL2+
first-party, BSD-only Neko Project 21/W rev104, ymfm BSD, and BSD/public-domain
font assets; corresponding source and all required notices must accompany any
redistribution. No firmware/disks included.

Kyuhachi's optional Lite package and source adapter reproduce the exact
review/duolite-kyuhachi-source-trial 42db413a18aa86411335dd721ba3593e4a99204d
source and review/duolite-kyuhachi-package-only 80f4f8ed507550fb328266939ff9f9ecdc8db148
input-repair/serialized-build proof. Previous package run 51011359588 produced
an AArch64 executable, strict audited linking with zero unresolved symbols,
and target-only loader/test fixtures. It did not prove physical game display.
The source archive and its named license are pinned by hash. This package is
off by default and only a source-derived build candidate; no RG DS runtime
binary or ROM/BIOS is copied. The `trial-ready` marker is package readiness,
NOT proof of physical display or permission to advertise a launch route.

The Lite qualifier withholds stock PC-98 even if its library is present.
Before enabling PC-98, qualify both actual target packages and separately test
the current display/input owner contract: inherited exact upper DSI-1 native
1080x1920 @ 60Hz with 270-degree logical rotation, BananaUI-owned lower DP-1
(or DSI-2 on SM7750), pointer/keyboard, pause and close acknowledgements,
save/restore, power and cleanup, audio and MIDI. Current Lite SDL does not
yet contain the old verified top-only dummy backend; no stale RG DS ports
library or unleased fallback is allowed. A future qualified registry must
replace the old stock NP2Kai launch with Kairo98 (or verified Kyuhachi), bound
to built-in payload and actual owner; stale NP2Kai settings may not override
that choice. Do not migrate or destroy old user files. The SM7750 native
package is not enabled by this Lite-only Kconfig.

BananaFront on Duo uses the existing Kairo compact pause-list renderer with
matching one-column navigation; this operates in its own top framebuffer and
leaves RA/BananaUI/standalone owners and non-Duo menu defaults unchanged.
The existing per-game libretro settings bridge chooses the compact Kyuhachi
style when the settings helper reports BananaFront. Original GBADS, BananaDS
and Peel3DS menu implementations are not modified.

## Kairo98 isolated ARM source candidate
Exact validated source archive above, CMake 3.31.6, GCC 14.3 Cortex-A73,
native target only (`KAIRO_BANANA_LIBRETRO=ON`), strict real AArch64 link:
unrestricted source DSO 1,750,624 bytes SHA256
`b3f4622cb74f50ef69ae6eddbfbbf5943c120d4de63de37786fa0c1861008fda`.
The added dormant Lite-only source guard DSO is 1,755,944 bytes SHA256
`a86f7918bc04e94ed13601d77314551f482cb26dd87fe2c2841165738608347b`.
Both pass API=1, name/version Kairo98 1.6.3-banana, ROM/BIOS-free
load/init/deinit, 12 exact extensions, and native direct dependencies.
No Android runtime, external binary or firmware. The target installs all
six exact source licenses and corresponding upstream notice with pinned hashes.

In actual AArch64 QEMU using an all-zero synthetic 1,261,568-byte HDM,
the guarded DSO loaded via the built-in BIOS and packaged free font,
produced three RGB565 callbacks and 2,048 PCM frames, then cleanly
unloaded. This is not a physical frame-rate, keyboard/input, MIDI,
display ownership or real-game test. The original synthetic file's
SHA256 stayed `92ecf3e62e8ea67a2e618b58cf57e6a8db0f7a4ca5891507d53854285fe108f2`; its new
copy under `saves/pc98/kairo98/a0855ca200d790ca/disk.hdm` had the same bytes.
The actual core exports no RETRO_MEMORY_SAVE_RAM and serialize_size=0;
both serialize/unserialize refuse, including after a successful synthetic
load. Do not show save-state slots as a supported operation or merge the
file-backed native working disk with another emulator's snapshot.

The Lite package guard retains `/data/saves/pc98/kairo98/<FNV-selected-ROM-path>/disk.ext`
when launched by the existing qualified frontend with its standard save
directory. An atomic exact selected-path receipt distinguishes FNV
collisions; existing unproven disks remain untouched and are not silently
imported. The same path is reused intentionally (moving/replacing the ROM
does not prove a new disk identity; use a new path for a different game).
The helper opens each destination directory without following symlinks,
rejects hardlinks/source inode alias, locks while using the separate disk,
and publishes a synced copy using Linux RENAME_NOREPLACE. No overwrite
fallback on a file system lacking atomic no-replace or directory sync.
Concurrent manual directory replacement after releasing the directory FD
and on-disk format behavior are not qualified; do not expose the runtime
before real stock Lite exFAT mount, ownership and synthetic blank media
write/reopen tests. The native original RG DS path and Kyuhachi menu remain
unchanged. No migration, no added ROM/BIOS, no registry or defconfig
activation. NP2Kai stays withheld.

Reproduction in scratch: cross-configure the archive using the normal
native CMake target and patch, with `-DKAIRO_BANANA_LITE_STORAGE_GUARD=ON`.
Build `test-lite-working-image.cpp` with the patched native include
directory, AArch64 C++17 and `-static`; name it
`test-lite-working-image-arm` in a scratch dir containing a `tmp/` folder.
Run `python test-working-image.py <scratch> <qemu-aarch64> /` for fresh
copy, edited persistent bytes, held lock, identity mismatch, legacy
without receipt, hardlink and symlink source/destination safety. Static
fixture uses `-L /` because QEMU prefix remaps the root directory when
opening dirfd paths. Build `test-kairo-disk-runtime.c` against the exact
archive libretro.h with target GCC/-ldl; use a synthetic blank HDM and
private saves/BIOS directory containing only the bundled free font.
Invoke target loader via `qemu-aarch64 -L / <sysroot-lib/ld-linux-aarch64.so.1>
--library-path <sysroot/lib>:<sysroot/usr/lib> <test> <actual DSO>
<blank.hdm> <absolute-saves> <absolute-fixture-bios>` with
`BANANA_ROM=/data/roms/pc98/fixture.hdm`; check actual source/copy bytes and
no real media paths.

## Kyuhachi X native package-only continuation (next Lite Beta)
The exact older `dj5927/bananaos_duo` run 51011359588 (head
`80f4f8ed507550fb328266939ff9f9ecdc8db148`) completed package-only.
Its authenticated artifact 17528577312 ZIP 643,964 bytes SHA256
`20fb7acee695782478df6f1b4dc8e4df13947f5d8e978c346c9907666704a1c4`
contains text-only evidence, not a reusable executable. The old actual
AArch64 output SHA256 was
`8efb425529c157159675cfd02ae8f2bfccfe1cbbe192b8b17ea6e9640bc76ecb`;
target loader closure, zero unresolved links, invalid native lease
refusal and *synthetic* DSI-1 1080x1920 rotated lease (one modeset, no
master claims) passed. It tested the former donor SDL, not current
Lite stock SDL. Never import that binary or its libraries.

Exact public corresponding-source archive 193,139,176 bytes SHA256
`2af253f845b2a1c38f466a3f0588658c1a3cb33b624b58111256fcbd9aa0697a`
was independently downloaded and validated; selective source inspection
shows the original Banana panel path requests accelerated OpenGLES2,
while the current stock Lite SDL accepts only a dummy software top
lease. The new source-only patch changes just the Lite native build:
explicit parent session, inherited lease, exact stock SDL mode, software
renderer, independent lower-panel FIFO retained. It fails before SDL
startup if ownership is absent; stock SDL independently validates the
actual DRM lease descriptor. No donor KMS/GLES library or fallback.

Native direct disk writes are separate from both Kairo and save states:
`/data/saves/pc98/kyuhachi/<SHA256(selected-path)>/disk.ext` and
`/data/states/pc98/kyuhachi/<SHA256(selected-path)>` respectively.
The exact direct source path and atomic no-replace copy receipt are
required, no unsafe original fallback for DOS imgmount. Existing old
native state trees containing disks or nonempty legacy saves are
preserved and rejected until owner-reviewed migration; no raw SRAM
or state interchange with Kairo. First private source contract
accepts only the selected disk image (no profile disk swaps, unqualified
host-folder/CD/tool mounts or automatic disk reset). Original RG DS
Kyuhachi behavior and menus unchanged. Actual ARM64 static helper
QEMU test (SHA256 `00a893ba30fd67f26ea28428de336543fb9ce957929b7ff5a27abfe13acb1d3f`)
proves held same-path copy, working edits preserved, mismatched/legacy
receipt, source inode alias and symlinks all rejected. This is not
physical exFAT or native gensei game execution. The new canonical paths
helper is dormant and tested on synthetic files only.

Pinned current Buildroot 2026.02.3 head
`679b9ead7620bbf193620d1ebf56f53c1764d37a` resolves the optional
`BR2_PACKAGE_BANANA_KYUHACHI=y` with two jobs and exact native
Mesa/SDL/FluidSynth dependency closure SHA256
`250d328591e9c29b06aea2305b176f56561efd295fae636b9bba49ff2bd1e209`
(99 distinct dependencies, no firmware, kernel, image target).
The new private manual package-only workflow builds the actual
current-pinned source and demands native ELF/target-only loader/
stock SDL lease-refusal and ARM helper tests. Outputs text-only proof;
normal defconfig, stock registry, owner marker, OTA remain unchanged.
The historical gensei compile requires at least 6GiB available RAM
and 4GiB free disk; the current shared machine cannot run it. The
full current native executable is **not yet built**. Package-only
marker `kyuhachi-duolite-stock-sdl-package-v2` must never be treated
as physical owner admission. The old Lite launcher refuses before
any writes. Future activation still requires actual updated package
link, private physical top/lower touch/pad/FIFO, audio/MIDI, state
write/load and return proof; single selected disk initially.

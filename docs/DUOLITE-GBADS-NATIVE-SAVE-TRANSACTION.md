# GBADS native canonical save transaction candidate

The actual private package remains compile quarantine. No runtime
marker, launcher, helper installation, game registry, real save
access or OTA. The future per-ROM helper is source at board/duolite
and intentionally absent from target installation until full
qualification (a removed main guard alone would still refuse).

## Admission and exact path

Native selectable game must be an uncompressed GBA ROM under the
admitted /data/roms/gba shelf, unique casefolded basename including
all GBA archive names, with no symlinks or ambiguous raw files.
Canonical /data/saves/gba/<basename>.srm must either be absent or
a single regular raw file of 512/8192/32768/65536/131072 bytes.
Reject relevant alternate .sav/.srm/.rtc/.flash in canonical folder,
legacy flat/core directories, beside ROM and known Store GBADS
save folders even when a canonical file also exists. No timestamp
comparison, automatic import, copying or migration. An unresolved
old native transaction recovery marker also refuses admission.
Create absent canonical directory only after identity/legacy check.
State slots remain /data/states/gba/gbads/native, no RA state path,
legacy move or battery save import. Recheck after per-game config
overlay and before actual core save open. User's patched ROMs,
GB/GBC and archive identities are not admitted into this initial
raw path. Hidden map/twin/logo/climb cores use NULL savePath in the
exact upstream and remain nonwriting.

Native emu_open refuses before gameplay if raw save admission or
VFile open fails or exact GBA loadSave rejects it. The GBA
GBALoadSave implementation takes the VFile, so its normal deinit
closes it. Only after accepted core load is the transactional VFile
armed. An unarmed close never publishes modified scratch bytes.
Stock RG DS GBADS paths, original menu and normal VFile unchanged.
The parent main compile guard still denies runtime. Actual user
state load uses SAVESTATE_RTC only in upstream (not SAVEDATA);
separate native slot paths are retained.

## Storage semantics

The actual native mGBA core maps a private memory fd, initialized
from verified canonical bytes, not the shared file itself. All
native mGBA active chip sizes and padded 128 KiB files are supported
as a bounded scratch representation (never silently truncate a
previously padded canonical file). On the game thread, capture
an immutable complete raw snapshot from that fd on sync. A
single async worker coalesces newer queued snapshots, writes only
within the canonical folder, checks previous inode/stat and exact
bytes, preserves previous raw bytes in .gbads-recovery.raw and
identifies them in .gbads-recovery.meta, fsyncs candidate, backup
and directory before atomic publication. New file uses kernel
RENAME_NOREPLACE. Existing file uses same-directory atomic rename
under the candidate's nonblocking single-writer lock. After
publication, fsync directory and verify exact new bytes before
removing recovery entries. Failures before publication leave old
canonical untouched; directory sync failure *after* rename leaves
old raw backup + marker, canonical may contain new bytes with
uncertain durability. No automatic recovery or overwrite of a
preexisting recovery file. A power/media failure cannot promise
durability even of recovery; report uncertain state.

Any async failure is sticky (phase + errno logged), stops further
commits and causes VFile sync/close and native process exit to
report failure, instead of silently pretending save succeeded.
Close takes final complete snapshot and joins the worker; it
does not abort a write, force-unmount or kill. A failed or unarmed
load cannot publish. Known failure skips exit autosave; a final
close failure after an already-written native state is still
nonzero exit, with private state separate from canonical SRAM.
No runtime fallback to a fresh empty save.

Important remaining qualification/admission blockers:

* POSIX replacement cannot compare a pathname and replace it in
  one atomic operation for an existing file on arbitrary filesystems.
  This candidate locks its own writer and compares exact bytes +
  inode immediately before rename, but an uncooperative external
  SFTP/sync/other core writer can race that boundary. RA/BF and any
  save-sync writer must cooperate in the same ownership lifetime
  (or a stronger verified transaction protocol) before activation.
  The old raw backup and explicit recovery marker mitigate I/O
  failures, not a promise to solve every external race.
* Physical removable exFAT RENAME_NOREPLACE, directory fsync,
  crash/recovery semantics, lock and metadata/permissions must be
  verified. Unsupported atomic/durability operation refuses;
  no speculative fallback. Slow or hung real fsync can delay
  native exit; safety requires waiting rather than dropping writes.
* Archive identity, patch variants, custom legacy folders and
  true two-way gameplay save/load against gpSP/RetroArch mGBA remain
  separately unqualified; raw-size equality alone is not proof.
* Do not install the helper, runtime, immutable owner marker or
  remove quarantine until actual private full link, raw/API proofs
  and hardware owner/PCM/ROM lifetime tests pass.

## Actual tests in this revision

* Host Python per-ROM synthetic tree: all five allowed lengths, fresh
  folder, legacy .sav, canonical duplicate/case/archive, invalid length,
  symlink and recovery conflicts, private state directory, wrong path.
  No canonical writes by admission.
* Host and ARM64 QEMU actual transaction implementation with mock fd
  VFile over the *real* pinned upstream mGBA VFile ABI: private memory
  maps, padded tail preservation, exclusive lock, no empty file,
  initial existing/new raw, failed unarmed load, external modification
  detected, five pre/postpublication fsync injection points, rejected
  rename, old raw backup/marker and blocked next session, asynchronous
  sticky error and close failure. Strict -Wall -Wextra -Werror.
* Exact official 1.9.1 patched emu.c/game.c/main.c source syntax checked
  host and ARM64; emu.c uses representative local native mGBA flags
  with exact upstream header subset, not the final generated CMake
  configuration. Exact prior 0001/0002/0003 patch stack applies.
* Follow-on private workflow probe now uses actual newly built
  mGBA VFile and the same transactional facade for 12 ROM-free
  new/padded type-specific close/reload checks plus the actual
  transaction fault test linked to native libmgba. Local probe syntax
  passed with exact upstream headers; actual complete link/run only
  future private job. No prior in-flight job modified.

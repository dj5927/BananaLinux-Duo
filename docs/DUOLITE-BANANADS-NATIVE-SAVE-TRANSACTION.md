# Dormant Lite native NDS canonical transaction

The existing BananaDS source-only adapter remains gated; this changes the
native package only, and the package-only build continues to install
nothing. The shared raw path is /data/saves/nds/<basename>.sav; existing
DraStic .dsv conversion and existing owner receipt/ambiguity rules are
unchanged. No automatic import, restore, state or existing file migration
is added.

Existing native package read admission is extended with a stable directory
lock held before the stock owner selection/converter through emulator exit.
A directory-wide exclusion intentionally serializes all NDS save slots,
including alternate case and archive names; exact canonical basename,
device/inode/size/timestamps/contents are separately checked. On the
Duo Lite pilot only, run-nds, run-bananads, run-drastic, run-nanods and
nds-saves all cooperate using the same inherited lock. Other boards'
original behavior remains as before. Native C++ independently checks
the lock inode and pinned save directory on open and before publication.
No symlink directory or lock, no new valid lock inode behind an existing
session, and an existing recovery marker blocks all cooperative launches
before conversion. No firmware, closed executable, or new engine admission.

Each immutable async snapshot is the exact admitted NTR chip size
(512 through 1 MiB). Existing bytes are copied to a unique exclusive
same-directory recovery file, a metadata marker and new candidate are
fsynced, then the directory fsynced. The previous canonical file is
checked again, then an atomic same-directory rename replaces it; a new
slot uses RENAME_NOREPLACE. Directory fsync then exact byte verification
establishes commit before recovery cleanup. Failures before publication
preserve canonical bytes; after publication and before its directory
fsync/verification, recovery retains old bytes and new canonical is
uncertain. If only final cleanup fsync fails after committed/verified
publication, new canonical is already durable: it may be safe and the
marker may be gone. Never promise a marker on that final failure.
No automatic cleanup of uncertain previous transactions; manual evidence
and recovery needed. Device/power-cut semantics not proven.

The actual native async writer latches a failure, stops emulation at
its normal stop check, refuses further raw/state writes and returns status
3 after orderly close, never forcibly kills the game. At the KMS quit
point, emulation thread is joined and final raw flush completes before
quick-resume state write. Dirty data that has not been staged when a write
fails cannot be guaranteed recovered, but old committed data isn't silently
replaced by incomplete output. Large/NAND retail save chips (>1MiB) and
DSiWare NAND exports are not covered by this qualification.

Host and AArch64 QEMU synthetic transaction fixtures inject all six fsync
phase failures, failed rename, competing lock, existing external edit,
new slot, exact bytes and unresolved recovery. Python fixture tests actual
competing separate process, same inherited descriptor across exec, missing
descriptor, recovery marker, lock symlink, old raw untouched. Full patched
emu.cpp/main.cpp/frontend_kms.cpp syntax succeeded with exact source and
JIT/ALSA/KMS/Gengis/2D configuration in host and AArch64. Private package
verifier now reruns transaction and Python fixtures after actual linked
ROM-free emulator test; this new job has not been dispatched here.

Still required: physical actual exFAT file + directory fsync, RENAME_NOREPLACE,
locking, power loss and recovery validation; actual two-way NDS gameplay and
native six-object display/audio ownership. Noncooperative SSH/SFTP,
external sync, direct native or other engines ignoring the lock cannot be
atomically excluded by POSIX rename. Existing source-only proof must not
activate the shelf, publish an image, or infer that an unqualified
SuperDraStic binary is lawful or native-compatible. Distinct SM7750 models
require their own hardware proof and policy adaptation.

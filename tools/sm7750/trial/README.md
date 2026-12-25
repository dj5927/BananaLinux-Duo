# SM7750 RGDS trial record exercise

Reference: dj5927/BananaLinux c7fbeb2a728c99e79fb744cd1265351296e4b0c4,
docs/FORK-BOOT-TRIAL.md and system/rootfs/usr/libexec/banana/{update,boot-guard}.
This is an independent test implementation of the five-field record and
guard decisions, without an extlinux or OpenABL writer.

Use a Linux host with Python 3, tmpfs at /dev/shm, gcc and optionally
an AArch64 compiler and QEMU. Compile in a scratch directory.

    gcc -Wall -Wextra -Werror -O2 "$SRC/trial-fixture.c" -o guard
    python3 -B "$SRC/test-trial.py" ./guard
    "$CC_ARM64" -Wall -Wextra -Werror -O2 -static "$SRC/trial-fixture.c" -o guard.arm
    python3 -B "$SRC/test-trial.py" qemu-aarch64 -cpu cortex-a53 ./guard.arm

Each process runs in a temporary owner-only directory. The candidate,
previous slot, version, root SHA-256 and start count are validated against
the expected canonical record. The trial starts at zero. The first and
second starts each save an increment before waiting. A third unconfirmed
start schedules the previous slot. A process lock serializes changes.
A per-boot latch additionally rejects duplicate starts and stale polling.
The harness simulates different volatile boot directories with numbered
latches. The trial file survives process restarts only.

The guard models 900 seconds for data preparation and 180 seconds for
the menu. The caller supplies elapsed times and observed flags. Data
readiness is explicitly required before confirmation, even if a menu flag
arrives early. The prototype UI contains the boot-ok path and its source
checks pending flips. The current private shared root has volatile data,
so it is **not eligible** to confirm a persistent-data boot.

An interrupted staged write leaves the original record in place. A recovery
decision writes only next.fixture, synchronizes it, then clears the trial.
That file is not a real boot selector. The tmpfs-only test never reboots or
writes to block devices, firmware variables, ESP or SD. An actual integration
must revalidate the board, card generation, pins, running and default slots,
fallback eligibility and fresh menu/data observations under the updater
lock. Power loss, on-card durability and hung-kernel rollback are untested.

## FAT16 persistence test

Use a disposable Linux host with Python 3.12+, dosfstools, util-linux,
a free loop device, mount privileges and at least 600 MiB free on /dev/shm.
Run only the trusted binaries built above. The harness creates its own
unshared mount namespace. Loop mappings are visible to the host kernel.
It formats a fresh regular file of 1,026,048 sectors under /dev/shm and
writes only the loop-backed test volume and temporary files. No handheld
or physical disk path is accepted. Do not run on a handheld.

    python3 -B "$SRC/test-fat.py" ./guard
    python3 -B "$SRC/test-fat.py" qemu-aarch64 -cpu cortex-a53 ./guard.arm

The lock and per-boot latch stay outside the mounted volume. The guard
stages writes, synchronizes file contents, renames, synchronizes the
directory and filesystem, then reopens and compares bytes. Each invocation
uses a fresh mount. Both directions test a read-only mount, exhausted space,
interruption before rename, duplicate guard, timeout, successful confirmation
and interruption between selector persistence and trial removal. A pending
selector stores the previous slot followed by the exact trial bytes. The
fixture only reconciles it after matching both records, observing the
expected previous slot, and receiving simulated identity, fallback, data and
menu success. A stale or mismatched selector blocks cleanup. Uncommitted
stage files are ignored and discarded with the test volume.

The harness checks for remaining loop references after unmount and runs
fsck.fat in read-only mode. Clean unmounts and injected failures do not
simulate abrupt power loss, real flash durability or an OpenABL boot.

# SM7750 offline slot view

The current early boot verifies one fixed root length and hash at the start
of p3. It directly mounts the opened block device and compares its device
number with the mounted root. A second SquashFS at a 1 GiB offset would
not be reached. The examined kernel lists loop and SquashFS as built in.
The existing PID1, card, boot choices and admission gates remain unchanged.

The original run-slot-view.py experiment constructs the Linux loop configuration in memory. It never
issues an ioctl, opens a loop device, mounts a root or installs an initramfs.
The backing file is disposable. The proposed mapping is read-only, autoclear,
bounded to the pinned length and positioned at zero or 1 GiB. Status fixtures
check the backing inode, filesystem and device, mounted loop number, read-only
state, flags, offset and size. The host and QEMU tests hash the corresponding
range directly on a temporary file. Digests calculated locally are test
inputs, not release authorization.

Build with assertions enabled on a Linux host, with current exported Linux
UAPI headers and OpenSSL. For a cross compiler whose sysroot lacks
LOOP_CONFIGURE, stage the matching exported linux/loop.h in UAPI/linux.
Use trusted build inputs from the merged root and compact study.

    for t in test-slot-view test-corruption; do
        cc -Wall -Wextra -Werror -O2 "$t.c" -lcrypto -o "host-$t" || exit 1
        "$CC_ARM64" -I"$UAPI" -Wall -Wextra -Werror -O2 -static "$t.c" -lcrypto -lpthread -ldl -o "arm-$t" || exit 1
    done
    ./host-test-corruption
    qemu-aarch64 -cpu cortex-a53 ./arm-test-corruption
    python3 -B run-slot-view.py MERGED.sqfs COMPACT.sqfs ./host-test-slot-view ./arm-test-slot-view

The static libcrypto link emitted glibc warnings about dlopen and resolver
functions. Exercises used local SHA-256 only. These binaries are not shipped.
Before runtime integration, authenticate the selected model and slot pins,
revalidate the external card generation, obtain the view through a held
descriptor, validate actual kernel status and hash the bounded view at zero.
Verify the mounted root against the mapped device and its backing chain.
A working counted fallback, independent recovery path and persistent data
qualification remain separate requirements.

## Linux kernel mapping exercise

The separate check-mount.sh harness requires a disposable Linux build host
with a private mount namespace, loop-control, free loop nodes, SquashFS,
Python 3.11+, gcc, libcrypto and losetup. Run with the privileges required
to create and mount read-only loops. Use only trusted local lab builds,
never downloaded or unreviewed images. Never run on a handheld. Loop devices
are kernel-wide even though mount visibility is private.

    bash check-mount.sh MERGED.sqfs COMPACT.sqfs

The script creates a fresh regular file in the working directory. The C
harness restricts the backing input to a read-only 2 GiB regular file. One
autoclearing loop represents the whole partition. A second maps the chosen
range, using the kernel to verify the actual mapping and read bytes through
the bounded device before mounting. Both mappings are read-only. The script
never detaches a pre-existing mapping. Failure to configure a free loop
stops the experiment. Mount targets are private temporary directories.

On WSL2 Linux 6.18.40.1 the A, B, A sequence read the prototype marker from
each mounted filesystem. For both slots the test also rejected simulated
card identity failures before attachment, before mount and after mount, a
wrong digest, and an invalid mount destination. The final losetup query saw
no backing association. The same test compiled to an AArch64 object. It was
not executed on the SM7750 kernel.

This exercises a real kernel mount, not a boot or an update. A caller must
supply a verified card descriptor and generation callback, authenticated
model and slot pins, and a trusted empty mount directory. The fixture uses
test-only inputs, deliberately chooses A again, and implements no firmware
selection, automatic rollback, slot writer or production PID1 integration.

## Partition preflight and private early-init build

A direct check of p3 byte zero rejects a healthy B if A has a damaged
superblock. Use probe_region for the p3 branch **before** any generic
partition-start read. Both the whole-disk mirror and partition reads must
include the selected region offset. Continue checking the original p1
and p2 sectors, model, card identity and disk generation independently.
The header checks the expected padded length, not the complete payload.
The subsequent mapped SHA-256 check still covers every padded byte.

The private experiment built separate static AArch64 PID1 executables
with A or B pinned at compile time. Both used the same reviewed carrier
sources on local copies and preserved the shared model checks. A card
callback rechecks the external controller path, card path and disk sequence
on the descriptor and sysfs. The shared firmware selection now follows
successful verification of the mounted region. No executable or private
sources are in this repository. The public helpers alone do not build PID1.

SM7750_PID1_HASH selects the existing local SHA-256 function on the bounded
descriptor at offset zero. The native integration built without libcrypto
and repeated the WSL private mount exercise with the kernel hash function.
The ordinary host tests still use OpenSSL. Build test-corruption.c as above
for both offset directions. The public fixture uses synthetic headers.
Separate private preflight tests used actual FAT, marker and root sectors
on the host and ARM64 QEMU. Neither test proves model detection on hardware.

These are lab builds. In particular no initramfs was replaced, no automatic
slot choice or fallback was exercised, and the private shell-free owner
handoff still requires real firmware, preload and boot qualification.

## Bounded recovery before runtime handoff

The follow-up private builds pin two distinct regions in a fixed order.
Each build prefers one and has one independent recovery pin. This is an
early filesystem recovery mechanism only. Neither region is discovered by
scanning. The pair must be authorized together before use. The test hashes
are calculated from local inputs, not authenticated OTA metadata.

Run the kernel exercise above with an additional argument.

    bash check-mount.sh MERGED.sqfs COMPACT.sqfs fallback

- A bad preferred SquashFS header with matching whole-disk and partition
  observations can select an independently inspected recovery region.
- A preferred mirror mismatch, unreadable mirror or foreign signature
  aborts inspection. A bad secondary inspection disables recovery.
- If the preferred mapped bytes fail verification, the second region
  gets at most one attempt. Its own descriptor, card identity, mapping,
  bounds, SHA-256 and mount checks still apply. The selection output
  remains empty on failure.
- Media changes, mapping errors, mount errors and post-mount cleanup
  failures never initiate a retry. A second verification failure stops.

Both orders passed the WSL kernel exercise, including injected incorrect
digest pins, media changes during verification, after mounting and before
the recovery attempt. Private host and ARM64 QEMU preflight tests separately
checked damaged headers in the mirrored sectors and a blank sibling region.
The local AArch64 PID1 builds were not installed. No success marker, boot
attempt counter, automatic retry after a hang, firmware selection, real SD
startup or persistence across reboots is demonstrated by this test.

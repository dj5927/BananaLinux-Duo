# Duo Lite signed private local update test (not public OTA)

An existing older owner-local image has the old immutable marker but lacks
the new private verifier/key/profile. It **cannot** accept this package. Do
not modify its flag on `/data`, remove its owner marker, edit the old feed or
write an old/live SD slot to make an update work. Preserve that installed card
and the owner's ROMs, saves, states, BIOS, settings and themes. Start the
supervised qualification from a newly reviewed *disposable* external SD.

The existing public updater remains denied on all owner-local/incomplete
roots. The exact owner-test marker used by the native SA launchers remains
root:root 0644 and `duolite-owner-local-sd-test-not-ota-v1.0\n`. A public
`/etc/banana/update-enabled` marker is forbidden on this profile. The new
separate root-owned read-only `private-ota-enabled` marker has content
`duolite-private-local-ota-test-v1\n` and **means supervised private test only**,
not successful physical A/B rollback, release, distribution or unattended OTA
qualification. It has no effect without an immutable owner identity and
Ed25519 public key, real hardware/external SD evidence, and the separate signed
update command. Ordinary owner-clean, reconstructed and public stages reject
all three private profile files; none is generated in those builds.

## First fresh owner profile and later signed file

1. Build the actual reviewed complete combined owner test root (all desired
   packages/SA routes, separately verified owner-local early firmware), with
   the new signed updater/helper source and explicit `private-ota-test.fragment`
   feature. The present old root has libcrypto but no OpenSSL CLI; the profile
   requires the actual AArch64 `/usr/bin/openssl`, not a host binary or a
   missing dependency. Re-review the resolved configuration, exact package
   graph, rights, actual root/boot assets and local reconstruction receipts.
   `tools/duolite/build-private-ota-openssl-cli.py` provides a bounded exact
   prior Lite source/graph package-only witness for this CLI toggle, checking
   source inventory, actual archive hashes and legal notices before the
   separately reviewed named compile.
   `tools/duolite/audit-private-ota-openssl-cli.py` verifies the actual target
   executable and its recursive preserved-target providers, compares new/old
   shared OpenSSL export ABI, then uses AArch64 QEMU with the exact preserved
   libraries for ephemeral Ed25519 sign/verify and altered-input refusal.
   Only the verified CLI is proposed, not unrelated binaries or rebuilt
   provider libraries. If the final root changes any providers, independently
   revalidate the actual final closure.
2. After the owner explicitly approves the supervised disposable SD and backup
   plan, prepare the private profile on the owner PC with
   `tools/duolite/prepare-private-ota-profile.py`. It verifies actual root
   artifact SHA/size, source and owner firmware receipts, exact reviewed
   updater/helper bytes, actual ARM64 OpenSSL CLI, normal owner test identity
   and absent prior/private/public markers. It requires an independently
   reviewed exact canonical input receipt hash. With explicit `--new-owner-key`
   it generates one owner-only Ed25519 keypair locally; the private key stays
   in the owner-private directory mode 0600, never in the image or repository.
   `root-profile` contains only the root-owned 0444 intended public profile
   files. This does not assemble any image. Separately compose these files
   into a **new ordinary reviewed** owner test SquashFS/SD image, retaining the
   exact original owner marker and all other root metadata/permissions. The
   root composition must produce its actual reviewed component readback; no
   existing installed image or raw host device is changed by the profile tool.
   For the expanded common SA test, the separate Stage1 root-only composer
   emits `duolite-current-expanded-unprofiled-root-v1`. Use its exact
   verified receipt itself (or its exact bound expanded independent review)
   as the source receipt and its exact bound owner firmware policy as the
   owner firmware receipt, consistently in both preparer and finalizer.
   Stage2 `tools/duolite/finalize-private-ota-root.py` requires that actual
   Stage1 receipt and a second independently reviewed canonical receipt
   `duolite-private-owner-root-finalize-review-v1`. This binds the Stage1
   candidate root bytes/SHA, the Stage1/source/owner firmware receipt SHA,
   exact three public profile file sizes/SHA and intended root:root 0444
   metadata, release/layout, bounded pseudo size, supervised backup/disposable
   SD acknowledgement and false public-distribution/physical-proof flags.
   The tool enforces the exact Stage1 format, matching actual root and
   unprofiled/no-SD/no-OTA/physical-negative scopes; checks the original SA
   owner marker, absence of public/incomplete profile, immutable updater
   bytes and actual target ELF OpenSSL; and accepts **only** the exact three
   public files in the profile directory. No key generation. It reconstructs
   a fresh SquashFS using the same LZ4 superblock profile, verifies every
   original inode, hardlink, symlink, xattr, mode, owner, timestamp and
   regular file byte hash, then proves the only additions are the three
   exact public profile paths. It emits a new root and
   `duolite-private-owner-root-finalize-result-v1` readback receipt, not an SD
   image. The separately reviewed boot/SD composer must bind that actual
   finalized root and the preserved exact Stage1 kernel/DTB.
3. For a newer combined target, reuse the same previous immutable owner
   identity and public key with that profile tool (do not make a new key).
   Generate the new identity from its exact new release and actual source/
   owner-local firmware receipt hashes. The target's reviewed root must
   contain that exact identity/key and test marker, no public or incomplete
   marker. Preserve the source receipts and original owner test marker.
4. `tools/duolite/package-private-owner-ota.py` requires the actual target
   `rootfs.squashfs`, `Image`, exact Lite DTB, actual source/local firmware
   receipt files, the previous immutable identity, matching public/private
   key, explicit private-only acknowledgement and independently reviewed actual
   input receipt hash. The canonical review schema binds all three exact file
   sizes/digests, both starting/target identity hashes, owner ID, source and
   firmware receipt hashes, and honest physical-rollback-test flag. It may
   describe an **untested supervised private candidate**; it must never claim
   physical success based on synthetic tests. The tool checks the actual
   root contents and signed bytes after creating the archive, writes a fresh
   local directory with three files (`*.update.tar`, adjacent
   `*.update.tar.owner-manifest.json` and `*.update.tar.owner-manifest.sig`)
   plus private-only notice. Keep all owner firmware/keys/packages local;
   never publish/upload the tar or a binary delta containing them.

The exact private identity canonical JSON includes board, family, SD layout,
release, an opaque owner ID, Ed25519 public-key SPKI SHA256 and current actual
source and owner-firmware receipt SHA256. The signed canonical manifest binds
the exact prior identity SHA, the entire target identity, entire archive name/
size/hash and every fixed payload member size/hash. An archive's self-described
checksum list alone is not authentication. The host packager signs only after
matching reviewed actual artifact bytes; the target verifies its own immutable
key, same owner/family/model and monotonic next release.

## Supervised local updater (future explicitly prepared card only)

On the newly prepared card, after exact initial boot/model/SD ownership, owner
backup and supervised test authorization, place the three local files together
under the card's `/data/banana/updates` directory. The dedicated local action
is `update apply-private-local-signed` on the absolute archive path; old public
Settings check/download/apply paths remain closed. Do not run this on an old
installed card, or use an editable `/data` flag to create identity. This source
route is independently gated and has no background/public download behavior.

Settings > System shows **Signed local update** only on the separate prepared
root with exact immutable root-owned test marker, identity and public key,
original owner-local marker, and no public/incomplete marker. Its distinct
page never runs the legacy online check, beta channel/download, public apply
or switch action. The read-only verifier scans only exact ordinary package
trios under the same mounted external SD, authenticates each local manifest
against the immutable owner key and exact newer owner/model identity, and
checks the signed name and archive size before listing it. This is a display
scan, **not** archive admission: actual archive/member hashes and card identity
are still verified by the dedicated writer after the owner selects a package
and explicitly presses A twice with the backup/disposable SD warning.
While the writer runs the UI locks input and waits for its actual child exit
and a fresh exact success status; it never unlinks another writer's status
record, and generic Settings close/reopen cannot discard a live writer.
Only then does it offer supervised restart; it
makes no physical boot/automatic rollback claim. No network requests or
private key files are involved in this Settings route. Before the prepared
profile exists, the old disabled Settings row remains informational.
The power daemon defers ordinary voluntary sleep/lid/power-button shutdown
only while this exact immutable private profile and a real live dedicated
writer holding the update flock are observed. A stale status or PID is not
enough. Critical battery/thermal shutdown or hardware emergency power-off
is not disabled. Keep reliable external power and do not remove the card or
hold a hardware emergency reset while the update runs.

Before staging, the verifier checks exact ordered live FDT, immutable read-only
SquashFS identity, external removable SD parent/disk generation, `/boot` FAT
partition and /data exFAT partition on the same exact GPT layout. The private
signed receipt is root-owned mode-0700 tmpfs, not exFAT. The verifier checks
both archive SHA and every authenticated member and reads the same regular
archive FD; unknown paths/symlinks/duplicate members/version/key/owner failures
refuse. The writer pins the verified inactive device descriptor, rechecks
external SD generation/root/boot/data before every chunk and commit, keeps the
currently working kernel/DTB and BLS recovery entry, and uses signed hashes in
tmpfs for inactive root/kernel/DTB read-back (never writable card checksums).
It updates only inactive p2/p3 and the same external FAT boot entry after all
checks. It does not format/migrate p4 or access internal Android/eMMC/EFS/ABL.

The original OpenABL recovery BLS entry remains a known-good manual fallback.
Selection is not yet proof of automatic bounded boot counting or power-loss
atomicity on a physical card; no unattended or public OTA is enabled. On a
genuine expendable card, verify the exact prior and new slot boot, both model
panels/input/audio lifecycle, save/data survival, failed signatures and wrong
SD/target rejection, interrupted staging/FAT/root writes, and selecting the
independent prior BLS recovery entry. Stop if any result is unverified. No
version downgrade archive is required or admitted for recovery.

## Non-device verification

```sh
python3 -B system/tests/duolite-private-ota-test.py
python3 -B system/tests/duolite-ota-family-test.py
python3 -B system/tests/duo-ota-feed-policy-test.py
python3 -B tools/duolite/test-finalize-private-ota-root.py -v
g++ -std=c++17 -Wall -Wextra -Werror ui/tests/private-ota-settings-test.cpp -o /tmp/private-ota-settings-test
/tmp/private-ota-settings-test
gcc -std=c11 -Wall -Wextra -Werror system/bananad/tests/private-ota-hold-test.c -o /tmp/private-ota-hold-test
/tmp/private-ota-hold-test
sh -n system/rootfs/usr/libexec/banana/update-duolite-rgds
```

Tests use ephemeral synthetic keys, ordinary files and made-up card metadata,
not an actual owner's key or raw media. They reject old identity alone, wrong
key/owner/model/version, malformed or altered signatures, archive/member hashes,
changed card/slot/device, wrong DTB, and test pinned FD semantics and existing
recovery-entry logic. The whole signed updater shell route is also exercised
with two ordinary-file slots and a synthetic FAT tree: only inactive bytes
change, the old boot entry and save sentinel survive, and a bad signature
leaves both slots and the recovery tree untouched. Live mount/block operations
are explicitly replaced in that fixture. These are source/non-device proof
only. The finalizer suite additionally composes a real, tiny synthetic LZ4
SquashFS with an ephemeral public key; validates preservation of original
hardlinks, symlinks and xattrs; refuses extras/private-key paths, changed
review, wrong file modes, wrong key/source and an already-enabled/public
Stage1 root. No actual owner key is created by these tests. An actual private
package must await a separately reviewed complete fresh root/profile and
owner-directed physical supervised test; an old disabled installed image has
no supported in-place migration from these files.

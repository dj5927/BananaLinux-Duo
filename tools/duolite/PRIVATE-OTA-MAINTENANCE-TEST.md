# Private Beta4 offline-updater smoke test

This is a version-metadata maintenance test derived from the already reviewed
private Beta3 owner root, not a new emulator/kernel build or general release.
It does not imply that a physical A/B boot/rollback has been qualified. The
normal Beta3 Stage1 composer, finalizer and public OTA gates are unchanged.

## Separate offline preparation (owner PC only)

1. Use the independently reviewed *finalized* private Beta3 packed root, its
   exact finalizer receipt, Stage1 receipt, original source receipt, owner
   firmware-policy metadata receipt and pinned squashfs-tools. Run
   `derive-private-ota-maintenance.py --describe-only` with the six input
   paths and exact `--pseudo-limit`; this reads the current root and emits a
   canonical proposed input review. It makes no image, profile or key.
2. Independently verify this proposed review against actual input hashes and
   source tool bytes. After the specific supervised version-only test is
   approved, run the same command without `--describe-only`, adding
   `--review-receipt`, `--review-sha256`, `--mksquashfs`, fresh private
   `--out`, and `--ack-version-only-private-test`.
3. The output contains one root-only SquashFS, distinct maintenance source
   provenance, and actual packed readback receipt. Four ordinary version
   files change: `etc/banana/release`, `etc/banana/version`,
   `etc/banana/build` (explicit OTA maintenance test label) and
   `usr/lib/os-release`. The existing immutable private identity changes
   only its release and maintenance provenance digest. The old public key,
   owner, family, board, layout and mode remain unchanged; the os-release
   symlink, all runtime bytes, markers, metadata, and xattrs are preserved.
   The source receipt describes the actual old input and reviewed derivation;
   it is not a relabeled Stage1 or new compiled-source receipt.
4. Independently verify exact new root/receipt, unchanged existing kernel
   and board DTB, target immutable identity and original public key. Only
   then use the existing `package-private-owner-ota.py` to seal the three
   actual target artifacts (rootfs.squashfs, Image and exact model DTB) with
   its exact reviewed package-input receipt. Reuse the original owner-only
   private key, never generate a different key and never copy it into the
   root, SD, package or public repository. Signing requires separate explicit
   scope review; this derivation tool has no signing or key access operation.
5. The eventual package consists of the exact update tar, canonical owner
   manifest and Ed25519 signature sidecar together. It is only for the same
   owner/device/layout running the exact finalized private Beta3 identity
   on the supervised disposable external SD. It refuses an older unprofiled
   installation, same version, foreign owner, altered manifest/package,
   wrong board/key/layout or wrong SD. Preserve the previous slot and
   shared userdata; physical reboot/rollback remains a separate owner test.
   No public distribution or network update is authorized.

Run `python3 -B tools/duolite/test-derive-private-ota-maintenance.py -v` on
Linux for the real synthetic packed-root test and rejection fixtures. The
fixture uses an ephemeral disposable *synthetic* key and no owner artifacts.

# Private Beta5 functional OTA from Beta3 or Beta4

This is an owner-private functional correction, not the previous version-only
Beta4 updater smoke test. The separate composer
`derive-private-ota-functional.py` does not rebuild components, sign anything,
access a private key, change a delivered SD image, or admit public OTA.

## Exact inputs and reviewed delta

Use the actual finalized Beta3 and version-only Beta4 packed roots/receipts,
the distinct Beta4 maintenance source receipt and original owner firmware
policy metadata receipt. Keep the originals unchanged. The composer checks
full packed Beta3→Beta4 semantics (exact four version metadata leaves and
private identity only), exact original immutable owner/key/model/layout,
previous updater and verifier, and both root/receipt identities.

After independent approval of actual fixed source, target ELF/script and
runtime/fixture evidence, place each exact ordinary artifact under a fresh
private staging directory `payload/<installed path>`. Place each actual
source/build/test evidence receipt under `receipts/<name>.json`. Build a
canonical JSON delta manifest with these fields:

- schema: `duolite-private-owner-functional-delta-v1`
- scope: `private functional audio/display/standalone launch correction; exact reviewed changed leaves only`
- board, family, layout, target_release (exact Beta5)
- beta3_root, beta4_root: exact measured `{bytes,sha256}` records
- changes: exact list of objects, each with `path`, `before` and `after`
  (measured bytes/SHA-256), `mode`, `source_commit` (40 hex),
  `source_receipt` (relative ordinary receipt path), and
  `source_receipt_identity` (measured bytes/SHA-256).

Review the manifest SHA independently. Select only the actual reviewed
functional paths (at least one runtime executable/script). UI-only is valid
when it is the demonstrated fix; do not change a working daemon, shared-audio
marker or route by default. The allowed paths are the explicitly enumerated
audio/display UI/daemon/front/runner leaves. If and only if an independently
approved correction requires retiring the existing shared-audio marker, the retired marker
is exactly `duolite-shared-audio-transport-retired-v1\n`; no arbitrary new
marker, deletion, addition, generic overlay, firmware, SA or Qt change is
accepted. AArch64 executable leaves must be AArch64 ELF, ordinary scripts
must retain their script kind. A source commit and actual build/test
receipt retained for every leaf do not themselves replace provenance review.

One additional finite launcher leaf is the exactly reviewed PPSSPP private
runner (mode 0755, pinned previous/new SHA-256 and source commit). It clears
only the persisted generated retry-state marker and helps distinguish exit
causes. No native PSP executable change or initial-crash fix is implied.

Run the composer with `--beta3-root`, `--beta3-receipt`, `--beta4-root`,
`--beta4-receipt`, `--beta4-source-receipt`,
`--owner-firmware-receipt`, `--delta-manifest`,
`--delta-manifest-sha256`, `--input-dir`, `--unsquashfs`,
`--pseudo-limit`, and `--describe-only` to emit a proposed canonical
input review. This is read-only. After independent approval of the review
SHA, remove `--describe-only` and add `--review-receipt`,
`--review-sha256`, `--mksquashfs`, fresh private `--out` and
`--ack-private-functional-test`. No physical or public qualification.

The output is root-only: one exact candidate root, distinct functional
source receipt, and packed semantic readback receipt. The four version
metadata leaves, immutable private identity (release/source digest only)
and reviewed functional leaves are the exact changed paths. Variable-size
replacement adjusts raw pseudo offsets without mutating other inode data,
metadata or xattrs. All original executables/data outside the reviewed
roster and owner/Qt/SA/private/public gate markers are unchanged.

## Two separate signed source identities

The existing signer and immutable runtime parser require an exact
`from_identity_sha256`. One manifest/signature cannot admit both Beta3 and
Beta4. Both owner identities have the same pinned key and target can be the
identical Beta5 root/kernel/DTB. After separate approval of the actual new
target, create two package-input reviews, one for each exact installed
identity. Reuse the same local owner key; never generate another. Run the
existing private package signer separately with each identity and distinct
private output directory. Verify actual tar/member hashes (tar should be
byte-identical if exact inputs are identical), but manifest/source-identity
and signature differ. Do not combine sidecars from different starting
versions; the identically named triplets must be kept in clearly labeled
from-Beta3 and from-Beta4 folders. Only the complete matching triplet may be
copied to the external SD's update directory. No delivery before actual
independent verification passes, no public release, and no physical
boot/rollback claim.

Run `python3 -B tools/duolite/test-derive-private-ota-functional.py -v` for
the actual nondevice synthetic packed replacement and exact two-start
identity refusal fixtures. No real owner key is used.

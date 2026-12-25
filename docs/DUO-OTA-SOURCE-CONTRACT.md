# Duo OTA source contract (not activation)

The new feed policy is original, read-only source for this repository,
`dj5927/BananaLinux-Duo`. It does not restore either excluded private
`duolite-ota-feed` overlay, publish an update, contain owner firmware, enable
the Settings update action, or grant a release/boot qualification.

## Device isolation

| Runtime board | Family design identifier | Current decision |
| --- | --- | --- |
| `duolite` | `duolite-rgds-v1` | Exact feed/archive validation source; boot/apply disabled until qualified |
| `duo` | `retroid-duo-rgds-v1` | Read-only contract, no feed or apply admission |
| `duolite-plus` | `retroid-duo-lite-plus-rgds-v1` | Read-only contract, no feed or apply admission |

The Lite identity follows DUOLITE-PORTING.md. The two SM identities retain
the distinct prior owner-local profile design, not an assertion of deployed
update families. Their separately pinned device trees follow the current
public kernel lock. The MBR signatures 42453331 and 42453332 identify the
separate regular-image persistence contract in
`buildroot/board/retroid-sm7750/owner-data-contract.py`; they are not A/B
admission. See DUO-FAMILY.md, DUO-FIRST-BETA-COMPOSITION.md and
`buildroot/board/retroid-sm7750/BETA3-PERSISTENCE-CANDIDATE.md`.

The helper `duo-ota-feed-policy` requires an explicit board even for its
read-only `--contract` introspection. It rejects SM7750 release selection
and checksums entirely, including Lite assets. The existing updater dispatch,
SM inert root audit and Settings denial remain unchanged. A shared SM SoC or
matching screen size is not a model entitlement.

## Lite future feed path

- A release must have a matching stable or prerelease tag/version and contain exactly one
  uploaded `banana-duolite-rgds-<version>.update.tar` and
  `SHA256SUMS-duolite-rgds.txt` from that same tag in the **current** repository.
  Drafts, missing/ambiguous assets, foreign or previous repository URLs,
  non-newer versions and malformed metadata are excluded. Source preview
  tags without both assets are not offered as updates.
- Cached feed/ETag names change to isolate the previous repository. Check
  output has bounded, single-line notes. Download revalidates the entire
  cached context (board, installed version, prerelease setting, selected
  tag, package, checksum URL and size) against the current feed and uses the
  parsed values, not mutable check fields. Duplicate/malformed/mismatched
  checksum entries are refused; SHA-256 plus archive family/version/member
  preflight must pass before the download is marked ready.
- The staged-root validator requires the clean helper as an executable,
  but still rejects the old excluded private helper and any OTA enable
  marker in owner-clean qualification roots. The updater continues to reject
  incomplete/owner-local-only roots and absent immutable enable marker.
  Download cache writes additionally require the exact removable SD runtime
  root/data profile; no override may point the actual operation at internal
  or alternate media. Existing board-specific A/B apply/switch guard and
  OpenABL recovery path remain required.

The helper only selects metadata; it is not a signature or firmware rights
grant. The actual archive contract remains strict to the Lite DTB, family and
member checks in `duolite-ota-preflight`. Never use the Lite layout/updater
on either SM7750 model. The current three-partition SM carrier plus planned
persistent p4 is not recoverable A/B. Both models need independent current
model-specific verified root, storage ancestry and boot/slot layouts, a
bounded inactive-root write/read-back plus recoverable boot-entry transaction,
model firmware and rights, power-failure/rollback and physical tests.
No SM slots or release names are inferred by this patch.

## Qualification gates and tests

The public packager and immutable enable marker remain closed; legal,
current image, exact owner-local firmware reconstruction and actual physical
boot/recovery/rollback evidence are prerequisites to any activation. A
firmware-containing update or binary diff is not appropriate for public
redistribution absent rights; the documented firmware-free/owner-local
reconstruction path still needs separate product and physical qualification.

Run regular-file fixtures without issuing device commands:

```sh
python3 -B system/tests/duo-ota-feed-policy-test.py
python3 -B system/tests/duolite-ota-family-test.py
sh -n system/rootfs/usr/libexec/banana/update-duolite-rgds
```

These exercise model isolation, exact current repository/tag/asset pairing,
malformed feed/check inputs, bounded checksums, archive member/version/hash
rejection, guarded disabled development mode and synthetic BLS recovery.
They do not establish on-device networking, distribution rights, firmware
ownership, real boot, live slot-write, or interrupted-power recovery.

## Independent Front branch

The RG DS Korean reference is dj5927/BananaLinux at c7fbeb2a728c99e79fb744cd1265351296e4b0c4,
system/rootfs/usr/libexec/banana/update. Lite uses the same GitHub-hosted JSON
index pattern. This branch reads ota/duolite/releases.json on
front/duo-family-20261225. The empty list means no available release.
Populate it only with qualified GitHub release metadata after uploading and
verifying all required assets. The private direct full-root transport requires
four assets for the same tag and model. These are the update tar, the Lite
checksum list, and the tar basename with .release-manifest.json and
.release-manifest.sig appended. The latter is a 64-byte signature. The
two-field compact GitHub index still needs all four assets. See
tools/duolite/front-ota for the isolated channel and replay tests.
A stable build ranks above a beta of the same version.
Disabling prereleases still permits stable updates. Caches are branch-specific.

Boot uses OpenABL BLS entries on Lite. A pending default different from the
running slot blocks another write. Before invalidating the inactive slot the
updater preserves the running kernel, DTB and recovery entry. After root,
kernel and DTB verification, the default entry is switched and read back.
The offline fixture covers A to B and B to A, pending update rejection and
incomplete slot refusal. Recovery entry selection is manual. Automatic rollback
and hardware power-loss behavior remain unverified. No release is enabled.

The Korean edition index at feature/dscore-rga/ota/512/releases.json in
dj5927/BananaLinux stores each asset as exactly size and browser_download_url.
For that compact shape the basename is derived and the entire expected
Duo release URL matched. Full API objects still require name and uploaded
state. Neither form authorizes cross-board or cross-repository assets.

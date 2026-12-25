# SM7750 OTA prerequisite checks (offline only)

Neither model is an admitted OTA target. This follow-up implements no slot
writer, bootloader installer, runtime marker, root mount, EFI variable write,
package feed, or publish process. `ota-admission-contract.py` is a separate
host-side predicate library, not installed in either image. Its synthetic
results are always non-admitting. Keep the existing feed policy and updater
denials in place.

## Known storage and model boundaries

The current model-specific owner-local test boot is **single-root**, not A/B:
p1 FAT16 with the explicit BLS entry, p2 diagnostic marker, p3 2 GiB read-only
SquashFS, and volatile `/data`. The separately documented proposed persistence
profile adds p4 exFAT only. On a normal MBR there are four primary entries;
neither p2 nor p4 is an inactive root. A shared Qualcomm SoC or the Plus
DT's secondary Duo compatible does not grant model identity. The old private
owner test contract was examined as architecture evidence; no private source,
device log, firmware, bootloader binary or owner token is included here.

The new standalone predicates cross-check the exact already documented p4
geometry against the expected model/family/ordered compatible bytes and MBR
stamp. Future normalized mount observations must resolve `/`, `/boot` and
`/data` to distinct block numbers on the very same external SD parent,
matching disk sequence, controller DT path, partition number, model stamp,
filesystem and restricted mount flags. The role of `/boot` here is a proposed
future read-only view of the candidate ESP for preflight, not a claim that
the original immutable PID1 mounted it. Partition shape is not filesystem
integrity; use the independent `owner-data-contract.py` exFAT boot-region
checker plus offline filesystem validation of the ordinary image. Never
derive parent's identity from a default `/dev/mmcblk0` or PARTUUID alone.

## Actual pinned bootloader capability and limitation

OpenABL's GitHub tag v1.2 resolves to `ae7dad0eec1cbd568f270e95b6ce401527e868c9`.
The source implements the Boot Loader Specification counted-name scheme:
[Core/Bls.c](https://github.com/OpenHandheldCollective/OpenABL/blob/ae7dad0eec1cbd568f270e95b6ce401527e868c9/Core/Bls.c#L68-L184)
parses the remaining/completed counters and emits a decremented filename;
[default selection](https://github.com/OpenHandheldCollective/OpenABL/blob/ae7dad0eec1cbd568f270e95b6ce401527e868c9/Core/Bls.c#L817-L844)
prefers a non-exhausted entry. If all entries are exhausted it can still
select the first; an independently working uncounted recovery entry is
essential. The [entry start path](https://github.com/OpenHandheldCollective/OpenABL/blob/ae7dad0eec1cbd568f270e95b6ce401527e868c9/Boot/Booter.c#L541-L583)
attempts a rename **before** launching but continues booting if that rename
fails. That means source support alone is not a guaranteed bounded rollback
mechanism. A loader banner or a configured default cannot prove a counted
boot attempt actually persisted.

[BLI reporting](https://github.com/OpenHandheldCollective/OpenABL/blob/ae7dad0eec1cbd568f270e95b6ce401527e868c9/Boot/Bli.c#L209-L223)
supplies selected entry and a count path on a successful rename. The
[boot-volume PARTUUID reader](https://github.com/OpenHandheldCollective/OpenABL/blob/ae7dad0eec1cbd568f270e95b6ce401527e868c9/Boot/BootEntries.c#L69-L100)
only recognizes GPT partition signatures. In our proposed MBR lane a
LoaderDevicePartUUID assertion cannot attest the ESP's external ancestry.
OpenABL selecting an explicit devicetree before model fallback is useful,
but does not identify the actual installed loader or prove the selected DTB
file on either physical model. No EfiVar/NVRAM change is proposed or needed
for the offline checks.

The counted-entry predicate requires an exact two-entry inventory, independent
unchanged recovery entry and body digest, a single proper decrement and
unchanged trial body, expected BLI selected ID and exact count path. The
exhausted-trial predicate requires the independent recovery entry to be
selected on a subsequent cold boot with no reported count path. These are
fixture names only: they **do not define a real partition layout or real
release filenames**. An observed rename or selection can still belong to an
unrelated ESP, and the subsequent root may fail to boot. None of these
predicates collect trusted live observations or turn their inputs into a
physical qualification receipt.

## Gate before choosing or implementing any actual A/B geometry

1. Obtain separate live, read-only boot evidence for each model (already
   working compatible external OpenABL, correct physical DT, kernel, explicit
   BLS/ESP selected path, readonly root and SD host ancestry). Stock Android,
   loader source availability or a matching file on a mounted card is not
   evidence of a selected external entry. Never alter an internal bootloader.
2. With separately qualified lawful owner firmware and actual common root,
   compose and validate the p4 persistent-only prototype against an exact
   independent geometry and filesystem receipt. Confirm ROM/save/settings
   survival by genuine removable-card tests. If absent or unsafe, reject
   persistence rather than silently emulating it in RAM.
3. Design a *distinct* layout with two independent bounded immutable roots,
   persistent data, independent model-specific kernel/initramfs/DTB per boot
   entry, and a stable recovery path. This must account for p2's current
   entrance marker, the four primary MBR slots, existing p4 data, unchanged
   model identity, FAT size and PID1 exact root hash/geometry and command-line
   validation. Do not repurpose the p2 marker, move p4 or assume an extended
   partition or GPT boot path works. Qualify a fresh image; never migrate a
   populated owner card automatically. There is currently no chosen geometry.
4. Prove actual loader and immutable PID1 on each model supply a durable boot
   attempt witness bound to the exact external ESP, card generation and selected
   root. Verify decrement survived a cold reboot, exhausted trial chooses a
   truly bootable previous root, and corrupted firmware/root payloads do not
   result in internal fallback. A failed rename/absent count observation must
   fail admission; an automatic path may not assume that it will decrement.
   If the present loader cannot provide a bounded rollback under interruption,
   do not enable unattended OTA. Do not write internal storage to fix this.
5. Test power interruption during inactive root writes, FAT changes, counted
   rename and successful boot confirmation. Demonstrate independently preserved
   previous root/BLS and safe data compatibility. Specify bounded same-card
   write/readback checks, no active-root writes, exact update manifests, model
   family/version/checksum and distribution rights before implementation or
   activation. No live update or release currently qualifies.

## Offline regression

```sh
python3 -B buildroot/board/retroid-sm7750/test-ota-admission-contract.py -v
python3 -B buildroot/board/retroid-sm7750/test-owner-data-contract.py -v
python3 -B buildroot/board/retroid-sm7750/test-sm7750-storage-session.py -v
```

These test two-model separation, geometry, mount identity/flags, count rename,
exhaustion selection and negative cases. The test uses made-up device numbers,
entry digests, boot counters and mount observations. Even its successful
shapes explicitly report physical, runtime and OTA admission as false.

## Cross-boot regression and size estimate

Run python3 -B buildroot/board/retroid-sm7750/test-rollback-sequence.py.
The sequence predicate binds one to three counter transitions and a later
recovery observation to one model, card and ESP fixture. The inventory after
each rename must match the next cold boot exactly. A substituted recovery
body may satisfy an isolated fallback check but now fails the sequence.
Unique synthetic boot IDs check replay in the input only. They cannot prove
a cold boot, firmware identity, loader persistence or successful rollback.

In the independent local size experiment the prototype SquashFS used
794801193 bytes. An isolated gzip SquashFS of the eight A53 loader
fixtures and their additional libraries used 105550764 bytes. Two copies
of that sum would consume 83.85% of 2 GiB. The arithmetic allowance per
copy is about 165.36 MiB before alignment, additional assets, packaging,
growth, and validation overhead. These are separate filesystem measurements,
not an assembled bootable root. The existing p3 is still single-root.
Absolute offsets, active-slot selection and PID1 behavior remain unqualified.
No geometry change, device access, card migration or boot entry write occurs.

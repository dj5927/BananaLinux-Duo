# Duo Lite internal install — isolated development prototype

**실기 설치판 아님 / Not a flashable image.** This branch adds only a regular-file
GPT simulator, an eMMC read-only preflight, and a separately tested internal A/B
routing contract. No live device write, no automatic Android change, no firmware
or OTA update, and no system/launcher/build configuration is modified. The tools
are not installed into the current SD firmware. The other Duo and Duo Lite Plus
(SM7750/Q7790) are deliberately out of scope.

## 설계 / Layout proposal

A first install would preserve **all original Android partitions before userdata**
with the same UUIDs, offsets and contents. It would recreate Android userdata at
a chosen size; that **erases Android's existing applications and user files**.
Never call this a data-preserving shrink. There is no repeat-install or erase
existing Linux workflow. A partition appearing after userdata is a hard stop,
regardless of its label. Android and Linux must be backed up separately.

```
existing Android partitions | userdata (user choice) | internal boot 256 MiB
                            | internal root A 1 GiB | internal root B 1 GiB
                            | internal data (remaining original userdata space)
```

Retroid stock GPT may have 88 entries in a 32-sector reserved array rather than
128 entries. The simulator grows the table only into verified-zero reserved
padding on both copies, with unchanged usable LBAs and existing partitions.
It preserves the original userdata start, including a stock non-MiB-aligned
but 4 KiB-aligned start; the new end rounds up to the next MiB boundary. The
protective MBR's saturated length sentinel is preserved and independently
checked against both valid GPT headers. This is not a live installation.

The new internal boot partition has an EFI System Partition type, independent
UUIDs and names (`banana-int-*`) to avoid collisions with an installed SD card.
The planned BLS entries choose roots by unique PARTUUID, not by label or fixed
partition number. Data and boot mount selection must use the same validated
internal parent as the active root. The current verified SD layout is **not**
changed. The 8 GiB Android / 6 GiB Linux writable data planning floors are
prototype constraints, **not** a measured guarantee of adequate Android OTA
space. Android version, actual snapshot/OTA and space requirements must be
verified separately before a write path is proposed.

## Safe usage now / 지금 가능한 테스트

All commands below are read-only or operate on a **new, ordinary local image**.
They have no raw-disk write backend. Neither `simulate` nor `plan-image` creates
an installable firmware: the internal regions are blank and BLS files are
reported as text. Do not flash the resulting image on any device.

With the Python 3 executable on a running Duo Lite's external SD Linux, copy
**only** `installer.py` to an ordinary writable folder and run:

```
python3 installer.py inspect-live
```

It checks the exact `retroidpocket,duolite` / `qcom,sm6125` compatible strings,
finds a unique non-removable MMC block disk via sysfs, verifies that the current
root is on a different SD disk, rejects mounted or mapped internal storage, and
reads both GPT copies using O_RDONLY. It reports geometry/UUIDs only; keep the
output private, not in a public issue. If Android's update state is unknown, the
output explicitly retains that blocker. `plan-live --android-gib 32` optionally
reports a proposed layout only. No writes or reboot occur. Do not substitute a
block device name, or make the checks more permissive, on failure.

On a development PC:

```
cd tools/duolite/internal-install
python3 test_installer.py
python3 installer.py inspect-image /path/to/synthetic-stock.img
python3 installer.py plan-image /path/to/synthetic-stock.img --android-gib 32
python3 installer.py simulate /path/to/synthetic-stock.img /path/to/new-simulation.img --android-gib 32
```

The simulator requires a new non-existing `.img` output, refuses block devices
and symlinks, and keeps the input unchanged. It validates GPT header/table CRCs,
primary/backup agreement, bounds, unique UUIDs and overlaps, preserves the
pre-userdata bytes, and verifies readback of GPT and protected partitions. The
new image has no copied old userdata. The test uses sparse synthetic 64 GiB
images, not vendor firmware or personal data. `boot_profile.py` asserts both
internal A/B slot mappings and refuses mismatched boot/data/root UUIDs, foreign
boards, wrong storage type and unsafe mount state. It does not enable OTA.

## Integration gates before an actual installer

1. Collect real **read-only** device/partition inventory and independently
   verified Android OTA/snapshot state, original Android recovery procedure,
   backup/restore of Android and Linux data, and exact source version. Verify
   the device is the SM6125 eMMC Lite, not a similarly named UFS model.
2. Qualify a dedicated internal root profile and real FAT boot / data filesystem
   construction using the selected firmware source. Existing `rcS` calls
   `duolite-sd-profile` and hard-codes SD partition numbers; it will refuse
   internal boots on purpose. Do not simply remove the guard. The internal
   equivalent needs verified eMMC layout, BLS PARTUUID roots, and a strictly
   separate hardware-gated initialization path. Never use SD first-boot growth
   or format-on-mount on internal storage. Do not include the existing SD-only
   firmware untouched in an internal installation image.
3. Build a dedicated, inspected install bundle, verify every byte and partition
   footprint. Validate external backup, restore, exact target, identity, battery,
   Android userdata reset and consent before any destructive action. A later
   manual installer must not touch unrelated GPT partitions, bootloader, EFS,
   RPMB, Android metadata partitions or Android firmware. Design recovery for
   interruption before/after each write and prove with regular-file fault tests.
4. Prove **both** Android and internal Linux boot, SD boot remains available,
   Android recovery and normal Android OTA work, and internal Banana A/B
   switches/rollback correctly. Existing `update-duolite-rgds` and
   `update-duolite-boot` are SD-only and remain unchanged here. The internal
   counterpart must independently validate boot, active/inactive root, data
   UUIDs, parent and manifests before performing an A/B transaction. Never run
   the internal installer as a normal OTA or distribute via the current feed.
5. Only after the above, implement the Korean menu and explicit final
   confirmation for the actual install, on the dedicated Lite branch. Physical
   boot and stock Android OTA still need qualification. No public flashable
   payload should be inferred from this prototype.

## Provenance

- [Current Duo Lite base](https://github.com/dj5927/BananaLinux-Duo/tree/c997016df0d3bcfd48745300f9c8a40d73240121): `buildroot/board/duolite/genimage.cfg`, `banana.conf`, `rootfs/etc/init.d/rcS`, `duolite-sd-profile`, `update-duolite-boot` and `update-duolite-rgds` define the existing SD-only contract.
- [ROCKNIX internal install example](https://github.com/ROCKNIX/distribution/blob/75c2a694a7193d5b1684a237aa52a1fee02ac5c9/projects/ROCKNIX/packages/rocknix/sources/scripts/installtointernal): reviewed concept; no code copied. Unlike its repeat-install logic, this prototype refuses all trailing partitions and does not treat Android preservation as Linux preservation.
- [OpenABL v1.4](https://github.com/OpenHandheldCollective/OpenABL/releases/tag/v1.4): standard boot entries, no extlinux dependency. No ABL image or flashing code included.
- [Android Virtual A/B](https://source.android.com/docs/core/ota/virtual_ab): snapshot merge and transient userdata capacity must be accounted for.

MIT for the new original Python source; existing project and external components
retain their own licenses. No proprietary files, raw device logs, ROMs, saves or
user data included.

## Beta 64 internal-root development candidate

The exact public [Beta 64 OTA](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.42-beta64)
was inspected locally with its published SHA-256. The on-device `rcS` and
`update-duolite-boot` hashes match the extracted payload, not the older source
snapshot. `stage_root.py` pins the root SHA plus both script digests, patches
only the internal mount segment, adds the internal boot resolver and explicitly
refuses the existing SD updater entry points in the internal candidate. It
uses a SquashFS pseudo-file metadata/data round-trip and rechecks the complete
unchanged inventory and file data hashes. No vendor binaries are committed.
The normal external SD image and the normal GitHub OTA feed are not changed.

`runtime_probe.py` verifies the active kernel root by PARTUUID, device-tree,
MMC parent, GPT and live mountinfo; it detects matching boot/data partitions
without assuming SD numbers or eMMC numbering, refuses unknown holders and
Android/inactive mounts, and rechecks after the vfat/exfat mount. The internal
candidate never invokes SD firstboot or formats missing partitions. No actual
hardware boot has been demonstrated.

The offline `stage_partitions.py` prepares a checked 256 MiB FAT16 boot with
both BLS entries, two 1 GiB root volumes, and an exFAT data volume, using
**synthetic** UUIDs. `assemble_test_disk.py` writes them only into a brand-new
ordinary `.test.img` built from the specifically named synthetic stock fixture;
checks GPT and partition payload readback and protects the pre-userdata prefix.
These outputs are intentionally not flashable. Tooling was pinned from Debian
packages (squashfs-tools 4.6.1, dosfstools 4.2, mtools 4.0.48, exfatprogs 1.2.9).
No actual Android userdata, device dump, or generated firmware is uploaded.

Actual installation remains blocked on a real Android recovery/backup and
snapshot/update preflight, hardware boot qualification, and a reviewed live
write transaction; internal-specific OTA/rollback is separate and is not
exposed by this candidate. Do not install the normal Beta 64 SD OTA to eMMC.

### Portable capacity selection (not tied to the developer's handheld)

`capacity_menu.py` derives the range and suggested choices from the current
read-only GPT. On an SD-booted Lite use the source scripts together to preview
`python3 capacity_menu.py` or `python3 capacity_menu.py --interactive`. This
is only a read-only planning menu, not the finished installer. The user chooses
Android capacity; no hard-coded device identifier, user UUID, userdata offset,
fixed eMMC index, or exact capacity is required. Newly generated PARTUUIDs are
unique for the selected plan. The root candidate's Beta 64 SHA is a **firmware
version pin**, not a per-owner restriction. Normal 64 GB / 128 GB marketing
capacities, alternative usable geometry, changing MMC index and different
partition UUIDs are covered by `test_capacity.py`; physical cross-device
installation and Android recovery/OTA tests are still outstanding. Do not
advertise all-device compatibility until those tests pass. Duo/Plus are excluded.

### Rescue, uninstall and rollback are different operations

OpenABL v1.4 documents **Auto** as internal-first. A connected rescue SD is
not evidence of external boot. Hardware qualification must explicitly select
the SD boot source even while internal Linux is present, then verify that the
running root belongs to the SD, not eMMC. Test Android boot and Android
Recovery independently; do not infer either from successful Linux startup.

OpenABL's [GPT classification](https://github.com/OpenHandheldCollective/OpenABL/blob/v1.4/Core/Gpt.c#L185-L203)
is based on physical location after userdata, not Banana partition names.
Its [uninstall operation](https://github.com/OpenHandheldCollective/OpenABL/blob/v1.4/Core/Gpt.c#L428-L461)
removes such entries and expands userdata, and a separate
[recovery request](https://github.com/OpenHandheldCollective/OpenABL/blob/v1.4/Efi/Uninstall.c#L524-L556)
requests a userdata wipe. **This is a destructive exit, not a backup restore
or Banana A/B rollback.** The restored geometry may match the stock extent,
but the expanded GPT table can remain at 128 entries instead of its original
88; Android applications, user files and Linux saves are not restored.
Do not use uninstall CFW as a routine OTA recovery.

Run `python3 test_recovery_contract.py` for offline assertions against the
64 GB and 128 GB synthetic layouts. The test verifies that the four proposed
Linux partitions are exactly the physical trailing entries, verifies intact
Android predecessor entries and expected userdata geometry, and demonstrates
why foreign trailing partitions must be refused. It does not run OpenABL or
modify a device. Physical 128 GB status: read-only plan validated on one unit;
64 GB status: synthetic validation only. Neither has passed a full internal
installation or recovery cycle. Release requires physical qualification of
both capacities, and independently verified backups and rollback/recovery.

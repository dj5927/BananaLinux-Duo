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

# First common Beta3: actual image assembly and hardware handoff
Source-only preparation. Do not expose the incomplete public root, private
owner firmware or any firmware-containing delta as OTA. No Peel/3DS.

## 1. Freeze actual common payload, not just a successful kernel
Use one reviewed RGDS-derived source tree and exact per-model Buildroot
configuration. Record source/rights lock, resolved config, common UI/daemon,
RetroArch/Ozone, BananaFront, core/SA version and file inventory, Korean
locale/font, save/state paths, ROM folder registry, menu and settings
features. Keep hardware adapters and kernels model-specific. Common feature
parity is not necessarily byte-identical executables: Lite is SM6125 and the
SM7750 targets have distinct hardware-specific compile/lease adapters.
Require equivalent admitted features, not copied donor runtimes or phantom
emulator shelves. Existing 14-core source-only baseline and actual
five-SA development lane do not by themselves admit all desired SA runtime.

The successful integrated legal step is a source/notice receipt, not a
finished root. Wait for actual target-finalize and static sealed proof.
The current public root workflow intentionally uploads no artifact, so
its runner's files disappear after completion: capture a future clean
component on a legally approved transfer route, or reproduce the exact
reviewed build locally on the already-authorized owner's Linux PC. Never
copy a previous private root as a substitute for the current target.
Record actual corresponding source and license/compiled-object obligations
before a public binary transport. No licensed assets inferred merely
from their availability in an upstream repository.

## 2. Lite: exact current source-built Image + DTB + own firmware
The previous historical owner composer requires exact Alpha6 kernel/DTB
and module hashes, and a private boot policy omitted from public source.
That is not compatible with a newer actual kernel. The new composer does
not inherit those boot bytes or copy a donor partition.

Use the actual existing five-SA work from its successful sealed
development-root build. Export the precise SA_INTEGRATED_SEALED_ROOT JSON
from independently verified terminal logs, with its SHA independently
approved. On that same build computer, with actual Buildroot out/images
and its matching kernel build files still present, invoke:

    python3 tools/duolite/compose-current-owner-sd.py record       --work <exact-existing-integrated-work>       --seal-receipt <reviewed-sealed-result.json>       --approved-seal-sha256 <approved-sha256>       --unsquashfs <reviewed-4.6.1-tool> --pseudo-limit <bounded-bytes>       --out <new-private-clean-witness-directory>

The helper repeats only static sealed verification and validates current
Image and selected DTB against exact actual linux-custom build outputs,
built stamp, kernel release and empty built-in firmware configuration,
complete root/module inventory and owner-clean marker. It emits only
witness and manifest; no upload/network/compile or fake physical receipt.
Keep its exact clean root, Image and DTB together; verify their corresponding
source and distribution rights separately. The current Lane must have
completed its actual target finalization before this command can pass.

The later seven-SA GPU development root has a distinct sealed result
(`GPU_SA_SEALED_RESULT`), and **does not** pass the five-SA record route.
Only after its actual target-finalize, sealed result, and private owner-only
composition rights are independently reviewed can it use the explicit
`--seven-review <private-review.json> --approved-seven-review-sha256 <sha256>`
arguments on *both* record and build. Keep this review off public Git and
never fabricate it from a successful build status. The schema
`duolite-seven-sa-private-owner-composition-review-v1` binds the exact
source identity (repository, commit, tree and inventory receipt), integrated
lock SHA, sealed-result SHA, clean root bytes/SHA, built kernel and DTB
bytes/SHA, kernel configuration SHA, owner firmware policy SHA, current
family/version, and explicit private removable-SD-only scope. The review
must permit private owner SD composition and must not permit GPU/SA
runtime, OTA activation, redistribution or claim physical boot. See
`expected_seven_review` for the required fields (it only describes the
schema and never creates an approval). The helper additionally repeats
the seven-SA source/admission/archive/notice checks and static packed
seal (all seven engines execution-admitted false, exactly 149 notices),
then preserves the immutable GPU development-inert marker in the private
owner root. No GPU/SA route is enabled by this composition, and the owner
test-only marker still prevents OTA writes. A separate independent
physical, runtime and release-policy qualification remains necessary.

Lite historical owner policy identifies 17 exact firmware files,
23,061,388 bytes. Fourteen are ROCKNIX extra-firmware vendor paths
(WCN3990 radio, Bluetooth board firmware, GPU ZAP, DSP/amp and modem/WLAN
remoteproc) whose public binary redistribution grant was not identified;
that package explicitly marks REDISTRIBUTE=NO. The exact a630_sqe.fw hash
matches the separately pinned Linux-firmware 20251011 recipe whose
LICENSE.qcom permits conditional binary redistribution on Qualcomm
platforms with original terms/notices. The two regulatory database files
are from a separately licensed regdb channel; exact file provenance and
notice review must be completed before including them in a public
component. The conservative current owner composer uses all 17 local
pinned files, not a new download. No OpenABL signed installer or ROM/BIOS
is bundled. Existing compatible OpenABL external SD boot is a prerequisite.

The exact authorized historical owner compact Alpha6 root is available
only on the owner's computer/library. If its approved root digest/bytes
are absent or differ, stop: obtain owner access to the exact known file
or review a new owner-policy source before reading any other payload.
Do not recreate missing vendor data or borrow another model's files.

Once witness, manifest and exact owner-policy SHAs are independently
reviewed, invoke on the owner's isolated Linux workspace:

    python3 tools/duolite/compose-current-owner-sd.py build       --witness <witness.json> --approved-witness-sha256 <sha256>       --manifest <manifest.json> --approved-manifest-sha256 <sha256>       --approved-owner-policy-sha256 <sha256>       --clean <same-clean-root.squashfs> --kernel <same-Image> --dtb <same-DTB>       --owner <authorized-compact-alpha6-root.squashfs>       --unsquashfs <4.6.1> --mksquashfs <4.6.1> --mkfs-fat <4.2>       --out <new-owner-only-directory>

PATH must contain reviewed mtools 4.0.48 and unsquashfs matching the
record tool. The helper validates every original inode/hash/xattr, merges
only exact authorized firmware, switches the immutable incomplete marker
to OWNER-LOCAL SD TEST ONLY, and confirms no module changed. It creates
new FAT16 256MiB at 16MiB (512-byte sectors, 8 sectors/cluster, reserved
8, hidden/bootable flags), unique GPT disk/partition identities, exact
BLS PARTUUID, and two identical 1GiB SquashFS A/B partitions. Total regular
file 2,432,716,800 bytes including mirrored GPT. No p4 precreated; existing
Lite first-boot code may initialize only a proved blank external data
partition. Both root tails are zero; verify all boot members, GPT CRCs,
both root hashes and gzip replay. Never open a live block device.
Output is private owner-local SD img.gz plus receipt, not distributable
firmware or active OTA. Preserve old physical boot card; use separate
expendable SD and verify writing with a trusted raw image writer.

## 3. Duo and Duo Lite Plus: distinct SM7750 owner profiles
The exact older private owner source commit f6137223089a0dc19cbd00d186e51e8e6d0b79c8
contains owner-local assembly and partition-builder scripts, owner manifest,
boot contract, PID1/session/preload/brightness/audio/radio helpers. That
carrier is the initial volatile diagnostic, NOT a persistent full Beta3.
Current public common build and prior separate actual kernel/DTB compile
are inputs, not yet a cold-boot/output receipt. Retain and source-bind
same-release common target, exact per-model kernel/DTB/modules, model
owner-admitted DRM/audio/input and data/session code. Preserve both
native top DSI-1 portrait rotation270 and bottom DSI-2, distinct touch,
brightness and 60Hz/120Hz hardware; do not copy Lite DP-1 or SD geometry.

Prior private owner policy 25 Duo / 26 Plus unverified redistribution
files: five WCN7750 wireless, one SQE, 19 board/audio/DSP/WPSS or ZAP,
and Plus-only haptic RAM. Separate canonical four (GMU, two regdb files,
source-generated BSD topology) have individually reviewed source/license
lanes subject to notice terms. Current owner-local composer keeps these
locally pinned as well. No blanket vendor image grant. Exact owner asset
input must match each model; no public restricted blob or generic fallback.

Existing SM7750 MBR/FAT16 volatile carrier:
- model signature 42453331 Duo or 42453332 Plus; p1 0c active LBA 2048,
  length 1026048 (FAT BPB 1026018 sectors), p2 DA LBA1028096
  len2097152 marker; p3 DA LBA3125248 len4194304 read-only SquashFS,
  33-sector zero tail. This is not Lite GPT.
- A distinct persistent p4 contract is type07 start7319552 length
  >=4194304 512-byte sectors (2GiB minimum), full-card-end 1MiB aligned,
  model -04 PARTUUID, external exact disk ancestry/diskseq, exFAT
  primary/backup/readonly filesystem proof. Current three-partition
  PID1 rejects p4 and current kernel has EXFAT=m, requiring exact current
  preload. The persistence check is source prototype, not yet boot gate.
  Do not label the volatile image as full firmware or assume p2/p3
  currently implement A/B updates. Need actual independent persistent
  model assembly, mount policy and physical proof; no mkfs/resize of
  existing user data or Android/internal storage.
- For future OTA, define model-specific recoverable slot layout/boot
  entry and inactive-slot transaction. Never apply Lite A/B updater or
  cross-model DTB to SM7750; either distinct true A/B roots or a separately
  qualified equivalent rollback scheme is required.

## 4. Actual first beta and subsequent OTA acceptance
For each bootable owner-local SD: verify cold boot both panels/touch/pad,
volume, sound/sleep/wake battery, radio, USB/SFTP, persistence data and
common launch/save/state paths, SA menus and native Vulkan lease only
when admitted. Test current physical Lite first; Duo/Plus separately.
Never advertise a disabled runtime because an inert ELF exists.
Require owner-local actual firmware availability and boot/rollback
receipts before release. If public redistributability of vendor files
remains unavailable, publish only independently licensed clean
components and an owner-local reconstruction method; the full privately
assembled image stays on the authorized owner's device.

The existing Lite package-ota.py and updater intentionally refuse owner
incomplete/test roots or absent immutable update-enabled marker. Do not
remove these guards. A public firmware-free OTA component can include
exact clean source-built root+kernel+DTB, model manifest, source/notice
inventory and signatures; it must be reconstructed with only already
authorized local firmware into an inactive slot before boot. Current
device lacks qualified target squashfs reconstruction workspace,
utilities and power-failure proof. Prefer owner-PC reconstruction for
first boot; qualify an on-device local merge with bounded memory/data
space, exact firmware bytes/permissions and independent read-back before
enabling automatic OTA. Preserve current root, boot entries and p4;
test interrupted composition/write, wrong model/version/hash, rollback
and unchanged user data on synthetic then physical expendable SD.
Separate release-policy commit only after legal+physical proof. User's
standing OTA approval covers completed qualified release; it is not
permission to distribute restricted vendor bytes or skip qualification.

## Synthetic verification of this source change
Genuine hash-checked Debian snapshot dosfstools4.2, mtools4.0.48,
squashfs-tools4.6.1 (matching current Buildroot pins) used only for
synthetic nonbootable Image/DTB and tiny fabricated root/owner fixture.
Current-version reconstruction, module preservation, current marker,
fresh GPT/FAT16 boot byte comparison, both A/B identical, gzip replay,
and actual existing current Beta3 owner-local root OTA rejection passed.
Actual kernel-image mismatch and built-in firmware config refusal tested.
No actual firmware, ROM, owner SD, real device or active build read/write
was involved. A prior old Alpha6/Beta1 boot-policy route remains intact.

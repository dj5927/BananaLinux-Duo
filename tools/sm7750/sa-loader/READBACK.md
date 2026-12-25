# SM7750 offline integration checks

Use only trusted build inputs in a disposable directory. These tests exercise
a non-bootable lab copy of the shared prototype. No device access or changes
to its startup session, partitions, per-model markers or core allowlist.

1. Extract the unmodified prototype p3 filesystem into a fresh tree.
   Copy the stage-sa.py result into usr/lib/banana/offline-abi. Include the
   matching PPSSPP assets, DuckStation data/resources and ARMSX2 bin/resources
   under PPSSPPSDL/assets, duckstation-nogui/resources and armsx2-sdl/resources.
2. In a separate tree include only seven additional ARM64 cores in
   usr/lib/libretro with their notices and blueMSX data. The experiment used
   local Family15 build products. No Lite system libraries or graphics drivers.
3. Pack each tree separately with mksquashfs using gzip, 131072-byte blocks,
   -noappend -no-xattrs -no-exports -all-root -mkfs-time 0. Extract both to
   new directories. Compare staged files to extracted files with diff -qr.
   Run python3 -B check-readback.py ROOT_READBACK EXTRA_READBACK.
   Run the companion test-core.c loader from tools/duo-scanout under QEMU
   against both sets with the same ROOT_READBACK libraries.
4. Run python3 -B tools/duo-audio/test-sm7750-pcm.py ROOT_READBACK DTB_DIR
   HiFi.conf --dtc DTC_PATH. Use ARMADA ELIZA HiFi.conf and the two DTBs
   named sm7750-retroidpocket-duo.dtb and sm7750-retroidpocket-duo-lite-plus.dtb.
   The reviewed config digest normalizes a UTF-8 BOM and line endings.
   QEMU runs the target aplay with synthetic input and file PCM output.
   The test checks 12000 stereo frames at 48 kHz, including the first frame,
   in S32_LE and S16_LE. Both model swaps and a changed UCM label must fail.

The measured files were 915189760 and 29745152 bytes. Their sum is 901.16 MiB,
leaving 122.84 MiB against a hypothetical 1 GiB budget. This is a size study
only. The second file is a separate overlay without activation. A 2 GiB single
root partition does not imply two usable slots. Neither file is a disk image.

The shared test session deliberately points ALSA_CONFIG_PATH at a playback
null sink. Retain that isolation until actual model-specific mixer routing,
speaker protection and headset switching have been qualified. No physical
sound, graphics, controller handoff, game performance or rollback is proven.

## Merged prototype and interrupted copy study

Use a fresh, trusted disposable Linux scratch tree with both sets of cores
and their notices merged without overwrites, retaining the prototype scope.
The one-argument check now also pins the fourteen baseline names.

    python3 -B check-readback.py MERGED
    python3 -B test-study.py
    bash compact-study.sh MERGED NEW_DIR /absolute/toolchain/bin/aarch64-linux-
    python3 -B pair-study.py MERGED.sqfs NEW_DIR/compact.sqfs SCRATCH_DIR

Use the same gzip SquashFS options as compact-study.sh for MERGED.sqfs.
The script requires GNU binutils, kernel 7.2.6 fixtures, depmod, QEMU user
mode and squashfs-tools. Run as the owner capable of preserving numeric
UID/GID. NEW_DIR and MERGED must be on the same filesystem. The compact
tree hard-links unchanged files, so treat both trees as immutable after
creation. Only fresh module outputs replace links in the compact tree.
Keep scratch paths separate from these trees.

The offline copy retained 1,619 unsigned module paths. GNU strip removed
debug information on separate output files. The check compares allocated
sections, BTF, module metadata and relocation listings for retained sections.
It also compares regenerated dependency, alias, soft dependency and symbol
indices. Signed inputs and unexpected ELF trailers fail closed. These checks
do not prove kernel acceptance or authorize modifying vendor modules.

The merged gzip SquashFS was 944,930,816 bytes. The compact copy was
278,687,744 bytes. Extraction reproduced bytes, modes, numeric owners and
symlink targets. The eight engine and 21 core loader checks passed on the
readback. This measures only the specified laboratory contents.

The pair experiment creates a new temporary 2 GiB regular file and models
two 1 GiB regions. It compares a half-copy against the expected candidate
digest, verifies the original region, retries the full copy and reads
selected files from each region by offset. It does not simulate a power
cut, mount a filesystem, choose a boot slot or establish recovery. There is
no boot entry, PID1 change, updater, firmware or model admission in this test.

## Correction for the SM7750 early module checks

The earlier 278,687,744-byte compact study is unsuitable for early boot.
Its stripped objects matched the runtime sections, BTF and relocation checks
but failed the actual module receipt check for both profiles. Do not use it
as a boot root. The compact recipe now keeps the union of modules named by
both original preload receipts unchanged and checks their hashes plus the
module indexes before packaging and after extraction. The original receipt
files are unchanged. Run python3 -B preload-pins.py ROOT to check a trusted
offline input. These local receipts are not an independent trust anchor.

The corrected root measured 279,654,400 bytes. In a private mount namespace
the original board, preload and firmware selection code ran as namespace
PID1 over the read-only SquashFS. The installed preload helper inspected
the two ESP DTBs with simulated sysfs data and modprobe --show-depends.
The old root failed with a module closure mismatch. The corrected copy
passed for Duo and Duo Lite Plus, with the Plus-specific touch module.
No kernel module was inserted and no device input was tested.

The owner-local Lab28 SD experiment uses this copy in A and the original
prototype root in B. It retains the shared diagnostic session, volatile
data and muted audio. The added core files and loader fixtures do not
enable new systems in the session. No automatic update feed, successful
hardware boot, rights clearance or public firmware release is implied.

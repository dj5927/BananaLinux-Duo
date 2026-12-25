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

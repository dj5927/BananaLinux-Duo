# Counted-entry lab

Use an unmodified trusted OpenABL source checkout at
[ae7dad0eec1cbd568f270e95b6ce401527e868c9](https://github.com/OpenHandheldCollective/OpenABL/tree/ae7dad0eec1cbd568f270e95b6ce401527e868c9).
The test links its Core/Bls.c, Core/BootEntry.c, Base and host support.
No upstream source or executable is bundled. Run in a disposable Linux
build environment under the same conditions as the parent FAT16 exercise.
Set SRC to the absolute trial directory and OPENABL to the upstream tree.
Rebuild both trial fixtures using the parent instructions first.

    bash "$SRC/openabl/build-picker.sh" "$OPENABL"
    python3 -B "$SRC/openabl/test-counted.py" ./picker ./guard
    python3 -B "$SRC/openabl/test-counted.py" ./picker qemu-aarch64 -cpu cortex-a53 ./guard.arm

The picker uses upstream counter parsing, candidate selection and next
filename generation. The test simulates the firmware rename on a freshly
created FAT16 file and checks both enumeration orders. The entry strings
point at nonexistent lab paths. Neither a kernel nor firmware is launched.
The driver synthesizes efivarfs bytes following Boot/Bli.c and Boot/Booter.c.
It requires the volatile attributes, exact UTF-16LE identifier and count
path, exact model-specific entry pair, unchanged content digests and the
same number of completed starts as the trial record. Missing decrements
and stale evidence fail. It does not authenticate the SD, EFI or model.

For both fixture models and both slot directions, the test selects the
independent recovery entry after two unconfirmed attempts. That case stops
at selection. It does not report a successful recovery boot. For confirmation
on either start, the guard must first accept the simulated menu/data flags.
The test removes the counter from the filename, remounts, verifies the
selected stable entry and only then clears the trial and remounts again.
No concurrent updater runs in this exercise. Real integration still needs
an authenticated ESP, atomic coordination with the updater, recovery from
interrupted confirmation and evidence from the installed loader.

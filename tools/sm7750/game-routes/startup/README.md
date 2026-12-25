# Shared owner launch helper timing

Private Lab48 only. From a disposable Lab46 tree use bash stage.sh ROOT
as root before packaging. This verifies the two input hashes, replaces
the files without editing any linked earlier image, and must be discarded
on failure. The new helper continues to read the board, command line,
device tree, mount table and owner marker on every request. The shell
starts Python without site initialization. The helper uses built-in file
access and byte checks in place of pathlib and the UUID regular expression.
No validation result is cached. There is no change to display ownership,
allowed systems, boot selection or device permissions.

Run python3 -B test-runtime.py ROOT ORIGINAL_HELPER PACKED_HELPER in a
disposable root build environment using trusted inputs, QEMU and an
unmodified extracted or mounted root. Use the original Lab46 helper as
the second argument. The last argument is the Lab48 helper under
usr/libexec/banana/sm7750/shared-owner-runtime.py. Fixtures under a
temporary directory stand in for both boards. No live card or device
is used. A wrong model, reserved identity, uppercase ID, wrong partition,
short ID and extra newline must be rejected for each model.

Eight paired starts per run, alternating order, both boards combined.
Median subprocess wall times in ms, including QEMU startup

| Environment | Original | Lab48 |
|---|---:|---:|
| Extracted build fixture | 1194.65 | 669.25 |
| Lab48 A SquashFS | 578.3 | 419.4 |

Host load affected timings. These are helper timings only. No game
startup, audio or physical hardware measurements were made.

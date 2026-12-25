# RGDS standard full-system OTA — source review

Original RGDS-style GitHub JSON index, compact two-field asset entries, stable/test ranking, normal update folder/list and direct prebuilt rootfs/Image/DTB installation without reconstruction. Existing authentication, complete members and hashes, fixed hardware/SD slot witnesses and readback remain internal. Validated source replay against exact Beta10 and the compiled private Beta11 candidate. Tests: 13 direct (including compact negative cases), 19 rollback, 10 normal wrapper, 8 BLS and 22 GPT/card witnesses. Includes portable source fixtures, exact provenance and MIT license.

The branch's index is deliberately empty; no firmware release is enabled. This is a source-only review. No owner-specific firmware, keys, ROM/BIOS, binaries or device logs included. Actual on-device Beta11/rollback qualification remains outstanding.

Archive SHA256 `c2a70c474355793bacd806c1e7b57c9ba8dbc0789a6354764ee0916d5b1e8817`; patch SHA256 `1a285a988088450d9eb47c3a41e9e6048e9da61e42490de04b14900a7c75fae9`.

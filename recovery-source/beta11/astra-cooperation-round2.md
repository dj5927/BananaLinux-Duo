# Selective Astra cooperation — source review only

Canonical SM7750 ELIZA UCM files and relative alias from exact Armada source; GPL-2.0-or-later provenance and license accompany the patch. Both board-specific DTBs accepted, opposite models denied, six staging fixtures passed; AArch64 libasound parser verified playback PCM 0/1 and capture 2/3. No hardware mixer or speaker call made. This does not alter the existing active image.

Duo-family performance profiles now address matched CPU policy domains while preserving actual thermal ceilings and explicit user-selected performance; no additional maximum-clock lock. Host fake sysfs, exact Beta10 ARM BusyBox QEMU tests and trace tests passed; legacy RGDS branch unchanged. NEON comparison showed pixel equivalence, not physical speed, and was not substituted. Patch is based on the isolated combined candidate, not a public firmware release.

SHA256 UCM `155fa18d892b683e98a0a0ecd48166b6c175ac4dd5a32679c1c26d7b42631f36`; profiles and diagnostics `2e202ba08e65789a923bd9177f12ecf662a839c6b528c7cfe7915721254fe4bb`.

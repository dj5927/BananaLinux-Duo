# BananaOS Duo Lite (fresh RG DS-derived port)

Read docs/DUOLITE-PORTING.md and docs/DUO-FAMILY.md before changes. Preserve the exact `rgds-base`
reference and common RG DS .41 semantics. Write hardware-specific code behind
an explicit Duo board gate. Use scoped donor file imports with commit/path/license
provenance, not entire old-fork UI or blindly copied binaries. Pin official
ROCKNIX sources and maintain original notices.

Never automatically change Android, eMMC, raw EFS or internal bootloader.
External SD only; never write an inactive slot or publish an OTA without
verified board, layout, family, manifest and checksum checks. Keep old RG DS and
old Duo repositories and release channels untouched. Do not publish raw device
logs, credentials, ROMs or saves.

No release or firmware upload from an incomplete port. Build artifacts must be
reproducible and independently qualify ownership, removable boot, A/B rollback,
display/input/audio lifecycle and exact feed. Explain physical test limits.

# Beta9 owner-local GitHub OTA — source review

Exact local base ed3fad3cb68846794d1f988b5f4337f92b9b78fa and reviewed source 2059890a223edc8dbc3e22889e795f7d01019d74. Standard Check/Download/Install menu, separate signed release and policy-grant trust, finite V1/V2 leaf update and support migration, deterministic local squashfs reconstruction, existing inactive-slot/readback and rollback guards. The patch contains production source and portable synthetic tests; no owner firmware, keys, signed update bytes or private full image.

Actual ARM64 UI QEMU Korean/English suite 15 cases passed. Full current root reconstructed byte-identically in QEMU, joined mocked GitHub + production reconstruction + file-only A/B writer fixture 11 cases passed. No physical update or public owner firmware approval is asserted. The public leaf OTA channel can carry only separately reviewed redistributable source-built components.

Patch SHA256: 96fd6767f6ff90608ed23f2ac6bc033cb938dd9cf8b7171864320d2822434fae.

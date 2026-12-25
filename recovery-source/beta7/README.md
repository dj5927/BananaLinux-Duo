# Duo Lite Beta7 — external SD witness correction (source only)

This patch is against the local Beta6 source snapshot commit bf5cd64b4703c40e429573b70522280675a62003; local reviewed source commit bab91d9f9074d0368257396c74931f20536330dd.

Linux MMC devices intentionally report removable=0; the private updater now checks the exact SD-only controller ancestry and DT properties, then retains the existing partition geometry, mount, generation, inactive-slot, signature and archive checks. Public OTA admission is unchanged. After first boot initializes the fourth data partition, restart once to refresh its GPT metadata.

Verified 15 existing signed-update tests and 28 external SD witness cases on the host. These are non-device tests; no claim of physical write, boot, rollback or public OTA qualification. The owner-only firmware, signing material and private image are not part of this repository branch.

Patch SHA256: 91c46e873fc81c31c7fa00abf1e98d6060e1faf296963850bc2e2324afe48173

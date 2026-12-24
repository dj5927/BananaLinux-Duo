# Duo Lite battery estimate across suspend

Scope: SM6125 Duo Lite PMI632/QG only, not SM7750 Duo or Duo Lite Plus. ROCKNIX SM6115 patch pinned 21d9dc6759cc3016c2e2e7244574c0e6a5a6bcd8 and original local Beta3 source use identical Git blob a0e23f450c5a66a64f1750d72c9c807e38b600b5. The follow-up patch preserves that inherited patch unchanged. Its Linux v7.3.5 source has SPDX GPL-2.0-only and retains the Linux Foundation, Linaro and Casey Connolly copyright/author notices. The derivative follow-up is GPL-2.0-only (see THIRD_PARTY.md). The board build hook sorts linux-patches and then banana-kernel-patches; 4-0082 follows inherited 4-0075 and 4-0081 and precedes unrelated 4-0200+ DRM patches. The original exact configuration enables CONFIG_POWER_SUPPLY=y and CONFIG_CHARGER_QCOM_SMB2=y; the owner-clean public rootfs retains BR2_LINUX_KERNEL=y and the same kernel/DTS. Pinned Buildroot rootfs-squashfs depends on rootfs-common → target-finalize → selected PACKAGES, so a clean successful rootfs target is expected to build selected Linux dependencies as well; actual patched kernel compilation must be established by the exact run logs/receipt. The target does not create or authorize a bootable image, owner firmware, OTA or release.

The driver reports software-integrated SOC rounded to one percent. A gap >60s is unobserved; the former discharging branch discarded it, while charging could integrate the instantaneous wake sample across it. Neither establishes sleep consumption. The follow-up discards the unobserved interval rather than inventing charge, invalidates capacity-learning span before a new anchor, and reports uncertainty with the read-only `fg_estimate_pending` attribute. Five 2s rechecks are followed by the normal 10s awake cadence, not a wake-up alarm. Fresh hardware S3_GOOD_OCV reconciles; a loaded or low-current live sample does not clear pending. A warm reset may restore the previous count but is marked pending until a changed valid hardware capture. No pending SOC is persisted. Existing low-battery, charging, thermal and regulation policy remains unchanged; default status shows ~NN% and About does likewise while pending. Third-party custom layout themes may not display the pending marker. The user-visible estimate is not a direct meter of coulombs.

Read-only device snapshot (unplug USB, note time, take before sleep and on opening; repeat after 15s and after a few minutes at rest):
```sh
date; cat /proc/uptime; cat /sys/power/mem_sleep
for f in type status capacity fg_estimate_pending voltage_now voltage_ocv current_now charge_full charge_full_design charge_now temp; do
  p=/sys/class/power_supply/battery/$f
  printf '%s=' "$f"; if [ -r "$p" ]; then cat "$p"; else echo unavailable; fi
done
for p in /sys/class/power_supply/*/online; do printf '%s=' "$p"; cat "$p"; done
dmesg | grep -E 'fg: (unobserved gap|rested capture)|PM: suspend (entry|exit)' | tail -20
```

The old image does not export the new attribute. `charge_now` is derived from the same SOC and learned full capacity, not an independent hardware counter. The reported `voltage_ocv` is load-compensated live voltage, not proof of fresh rested hardware capture. Do not infer exact mAh or sleep power from these fields alone. With design 6134mAh, one percentage point over ten hours corresponds to roughly 6.1mA if (and only if) SOC and full capacity were accurate; no sleep power measurement was made.

After applying kernel patches, test the actual functions with:
```sh
python3 tools/duolite/test-pmi632-estimate.py /path/to/linux/drivers/power/supply/qcom_smbx.c
```
Host synthetic cases check normal awake integration, both stale charging/discharging, failed read, bounded recheck startup, fresh and duplicate rested capture, IRQ ordering, stale full flag, backwards timestamp, persistence, and warm/cold reset. This does not replace actual Kbuild, physical sleep and battery measurement, or real hardware verification.

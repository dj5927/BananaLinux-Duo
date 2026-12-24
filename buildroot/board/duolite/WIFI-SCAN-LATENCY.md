# Duo Lite Wi-Fi network listing: source audit and event timing

The exact delivered alpha.3 source tree is
`824b36ba690a52598ad01c771df28c47bebf6b69`
(commit `ba4c734d5325a64bd71a7146f72c50f0911676ca`). This is the
SM6125 Duo **Lite** lane, not the SM7750 Duo/Duo Lite Plus Wi-Fi driver.

- The [ROCKNIX WMI-TLV PMF fix](https://github.com/ROCKNIX/distribution/commit/98e43df)
  is present byte for byte in alpha.3 as kernel patch `4-0213`, SHA-256
  `6fb667db617e7db7adc9de1a08baa181a8f9534b372e6a24e667cdeb93325a51`.
  It uses the proper PMF indication after association and resolves impaired
  traffic on protected-management-frame networks. It is not a scan-list timer.
  ROCKNIX's separate [firmware experiment](https://github.com/ROCKNIX/distribution/commit/830da41)
  was [reverted](https://github.com/ROCKNIX/distribution/commit/570cc97).
- The [pinned ROCKNIX WCN3990 scan workaround](https://github.com/ROCKNIX/distribution/blob/21d9dc6759cc3016c2e2e7244574c0e6a5a6bcd8/projects/ROCKNIX/devices/SM6115/patches/linux/0078-wifi-ath10k-wcn3990-firmware-workarounds.patch)
  is present byte for byte as `4-0078`, SHA-256
  `ea507a61b238723b038e5b1fc9c5ae66557f47f113f602f9ededff36442df204`.
  It forces passive 5 GHz scanning on the radio family because the firmware
  may not tune during active scans. Passive/NO-IR/DFS channel behavior can
  take longer than common 2.4 GHz scanning; do not remove the workaround,
  pick a guessed region, or weaken PMF, SAE, regulatory or power settings.
- Alpha.3's listing helper also waits a fixed **3 seconds** before reading
  the cache, even if the driver completes much earlier. On cold startup it
  looks for tabs with nonportable `grep '\t'` syntax and can add another
  six seconds; on warm search it can read stale or still-incomplete results
  after 3 seconds. The 15-second UI refresh interval is scheduling for the
  *next* scan, not what holds the current list. This is a proven software
  penalty, not a measurement of the user-device RF scan.

The proposed Lite-only helper uses the already packaged wpa_supplicant 2.11
local control socket. It subscribes before sending `SCAN use_id=1`, waits
on that numeric completion ID, or a new completion on the same interface
when an in-flight scan legitimately replies BUSY. It reads the list only
after completion, with a hard 9-second helper cap. On a failed search,
the UI marks prior rows as previous, rather than representing an unavailable
result as no APs. Other boards continue using their current scan path.
Neither the 15-second periodic interval nor the network connection helpers
are changed. Nothing changes firmware, Wi-Fi country, encryption, PMF,
power settings, association options, normal background autoscan, or DHCP.

Timing is recorded in one volatile `/run/banana/wifi-scan.last` JSON
record: time waiting for the shared startup lock, supplicant prep,
scan request/ack/driver event/list availability and status. Stage values
from the helper are relative to its monotonic start in milliseconds.
The record contains no network names, identifiers, credentials, or
packet captures. This is not a Wi-Fi startup or worker service.

`python3 -B system/tests/duolite-wifi-scan-test.py -v` uses an
in-memory control-protocol transport: fast fixture completion, a late
5 GHz row beyond the old cutoff, cold daemon readiness, ID mismatch and
early event ordering, BUSY, empty fresh results, timeout, cancellation,
protocol failure and monitor detach. End-to-end timing on each physical
board/AP and 2.4/5 GHz coverage remain separate validation.

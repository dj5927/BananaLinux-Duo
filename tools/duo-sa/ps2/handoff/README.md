# Lite PS50 lower-panel pause and resume

Use a disposable copy of the private SA45 UI and extracted root. Run
bash apply.sh UI ROOT, then rebuild main.cpp and relink banana-ui with
the original Lite flags. The script checks exact pre- and post-patch
hashes. Do not apply the zero-context UI patch to other revisions.

The ARMSX2 bridge reads a result file, and BananaFront reads its status
file. Neither file wakes the reader on change. While sending or waiting
for PAUSE or RESUME the UI caps its usual wait at 12 ms. The bridge uses
10 ms for the first 300 ms of these requests, then returns to 50 ms.
Playing, editing, recovery, save, load and speed changes retain their
ordinary wait policies. Only a matching acknowledged PAUSE unlocks the
lower controls. No held input is queued for later activation.

From this directory on a trusted Linux build host with Python 3 and g++

    launcher=ROOT/usr/libexec/banana/run-owner-armsx2
    python3 -B test-wait.py "$launcher" UI/src/main.cpp
    python3 -B test-roundtrip.py UI/src "$launcher"
    python3 -B ../resume/test-bridge.py "$launcher"
    g++ -std=c++17 -IUI/src ../resume/test-late.cpp -o /tmp/ps50-late
    /tmp/ps50-late

The replay compiles Armsx2OwnerMenu and uses the actual Python bridge
with a temporary directory. It models both polling schedules on the
host, rejects stale replies and supplies synthetic engine results after
3, 8, 16, 24, 32, 41, 52 and 76 ms for both pause and resume. It excludes
physical button events, drawing, emulator work and actual device latency.
It does not assert wall-clock timing thresholds on a shared build host.

| 16 simulated replies | Old schedule median | New schedule median |
|---|---:|---:|
| Staged bridge | 100.3 ms | 54.3 ms |
| Packed bridge | 100.3 ms | 42.3 ms |

One staged reply took 100.6 ms with the new schedule. A shorter poll
interval cannot bound scheduling delays. See ../evdev for input replay.

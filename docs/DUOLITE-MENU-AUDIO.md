# SM6125 Duo Lite first menu cue

The first private RG DS-derived Duo Lite image plays the menu through
the RG DS worker. That worker only opens ALSA when a cue is requested,
only keeps playback warm for 20 seconds, and does not prewarm on boot,
game return or resume. The old, unrelated Duo Alpha.5 physical trace
measured 1–50 ms in PCM open and 701–962 ms in ALSA setup. That trace is
evidence of a potentially expensive cold setup on this hardware, not the
measured cause or duration of the private Alpha.1 symptom by itself.

On the immutable Duo Lite board marker only, BananaUI now primes with
silence on its worker during boot, during the menu's game-return
animation, after the existing resume notification, and on ordinary
menu undim (the daemon actually removes its dim marker). Normal stereo
and mono cues share a 48 kHz stereo PCM. Other boards keep the original
audio worker. A warm route is bounded to 60 seconds; output changes
only reopen on different route content. While the daemon is still
publishing its startup/neutral route, the worker waits for a non-null
PCM briefly and retains at most the latest cue, not a queue of clicks.

There is no mixer, volume, kernel, DSP, EQ or game-format change. ALSA's
expensive open/config/drop/close calls never hold the Duo cue lock. A
running game owns the device until the menu explicitly reclaims it; a
fast game exit can queue the warm-up behind its still-closing device.
A stalled write is cut short and suspend recovery does not enter
alsa-lib's unbounded resume loop. An in-flight kernel setup/close is
not forcibly interruptible; the existing game handoff wait is bounded
to 500 ms. We do not promise instant sound after long idle or when
undim is triggered by the same press as the first cue; those cases can
still need a cold PCM. Cold ALSA time is not removed from the driver.

Duo logs identify game return/resume/undim and separate route, open,
setup, recovery and close timing from the first cue's **ALSA acceptance**.
These are software timings, not speaker latency. For later hardware
comparison, collect a fresh cold boot, menu after game, suspend/resume,
ordinary undim, and headset change; listen separately from the log.
Check idle power/PCM ownership as well as sound response.

Run ui/tests/duolite-menu-audio-test.sh with a writable TMPDIR.
It uses the production Sound API with delayed mock ALSA, never a device.
The harness checks cold/null route and ready-cue timing, shared format,
actual route changes, suspend recovery, a stuck PCM, and release/
fast game-return. Real hardware has not run this patch.

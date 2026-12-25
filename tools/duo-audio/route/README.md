# Duo Lite audio handoff regression

Apply idle-prime.patch with patch -p1 to the independent P10 UI source.
The production client is selected by its exact ALSA_CONFIG_PATH. The
test build selects the same behavior with BANANA_MENU_AUDIO_TEST_ROUTE.
Build route-check.cpp with the UI's sound.cpp, ALSA and pthread flags,
including the UI root on the include path and the following definition
as one compiler argument (keep the C++ string quotes):

    '-DBANANA_MENU_AUDIO_TEST_ROUTE="../probe-route"'

Run bash test-route.sh ARM64_TEST TARGET_ROOT UI_ASSETS. The harness
uses a disposable ALSA file sink. A null route lasting 1750 ms exceeds
the old 1500 ms prime budget. A later 130 ms null interval must not
acknowledge guest handoff. The old build acknowledged during this interval.
Keep the existing overall launch deadline and avoid replaying expired clicks.

An independent ARM64 PipeWire fixture injected 175 ms of EAGAIN into
the first idle write. An idle-only grace period avoids a costly client
reopen. The no-progress budget stays at 160 ms for real cues and 30 ms
on release. A successful write measures ALSA acceptance only. Measure
amplifier wake and speaker output separately on hardware.

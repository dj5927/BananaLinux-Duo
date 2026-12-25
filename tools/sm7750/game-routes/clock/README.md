# Muted SM7750 RetroArch timing

The private Lab36 ALSA default is a null PCM. It accepts synchronous
writes without waiting for a DAC. When a page flip also does not block
(for example, with vsync disabled), neither output limits the game.
RetroArch 1.22.2 runloop.c uses the core FPS for normal play with
vrr_runloop_enable. This software timer does not enable a physical VRR
mode. A fastforward_ratio setting alone does not engage it in normal play.

Stage with Python 3.10+ on a disposable copy of the private Lab36 root.
The launcher and ALSA template hashes must match. The replacement is
atomic so a hard-linked source stays intact. Never stage on a live device.

    python3 stage-clock.py /path/to/disposable-root
    CC=aarch64-linux-gcc python3 test-clock.py /path/to/disposable-root /path/to/disposable-root

Use a trusted ARM64 target with qemu-aarch64 and the matching compiler.
The first argument supplies RetroArch, libraries and the muted PCM. The
second supplies the staged launcher. The test extracts its clock block,
checks the environment guard, then passes its output through RetroArch's
appendconfig path. A synthetic core emits a black frame and silent stereo
samples at 50 and 60 Hz. The null video backend deliberately removes
page-flip waiting. The control timings are diagnostic only. Each of three
one-second intervals with the fix must be within 80 ms, including startup.
Run again on the mounted candidate root before image qualification.

Lab38 uses the software timer and skips opening ALSA only inside the
existing SM7750 owner-test branch with the exact muted profile. It leaves
fast-forward, frame swap settings, Lite and real playback profiles alone.
A blocked KMS flip, slow emulator, controller focus, thermal throttling
and actual A/V sync require separate tests. This is not a fix for low
Saturn FPS. The public root continues to reject unqualified SM7750 sessions.

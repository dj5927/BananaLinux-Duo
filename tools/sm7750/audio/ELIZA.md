# Duo and Duo Lite Plus ALSA use cases

The Lab48 root includes ALSA but lacks both the eliza card alias and the
RetroidPocket/ELIZA use cases. Lab52 stages only the two original UCM files,
their relative symlink and the distribution license notice in a private
external SD build. The recovery slot stays unchanged.

Use a Linux checkout preserving symlinks of [Armada at 06a11db](https://github.com/armada-os/armada/tree/06a11dbedea8aca87e6c0dcffb47e7b006bdba91).
Inputs live under system_files/usr/share/alsa/ucm2 at RetroidPocket/ELIZA
and conf.d/eliza. Preserve Teguh Sobirin's original headers. LICENSE.md
describes GPL-2.0-or-later for Armada originals and separate upstream
terms for bundled content including device profiles. The staging tool
does not authorize redistribution. No donor config is included here.

Run in an isolated build VM with QEMU user mode on a disposable copy of
the shared Lab48 root. Discard the copy if staging fails.

    python3 -B test-stage.py ROOT ARMADA_CHECKOUT
    python3 -B stage-eliza.py ROOT ARMADA_CHECKOUT
    bash test-eliza.sh ROOT

Repeat the last command on a read-only mount of the new SquashFS.
The test verifies both hashes and the link, then makes a temporary virtual
card alias and substitutes TestEliza for the missing hardware card ID in
that temporary copy only. The target alsaucm reads speaker PCM 0 and
headphones PCM 1, stereo channels, priorities 100 and 200, the headphone
jack control and speaker mute relationship. No verb is activated.

Both device trees passed the offline preload simulation against Lab52.
Real boot still enables GPU only. The session selects a null ALSA playback
device. Hardware discovery, speaker calibration, live jack switching,
latency and sound output remain unverified. Do not enable output merely
by removing the muted configuration.

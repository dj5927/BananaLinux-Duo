# Lite Audio17 private SD experiment

The Family15 DuckStation and GBA DS environment filters dropped the ALSA
client path. Direct ALSA could then compete for a PCM still held by the
menu's PipeWire server. Both launchers now carry the canonical private
client tuple only when the parent selected that exact ALSA config.

SuperDrastic uses a private namespace with direct PCM. The supervisor
takes a request lock and waits up to three seconds for the server to stop
its children and release ownership. Both descriptors stay in the supervisor
and close on exit. The supervisor starts the guest only after acquisition.
The audio daemon observes release and rebuilds from the current route.
This does not change the guest device allowlist, mounts or network.

## Local workflow

Use a disposable Family15 root. In usr/libexec/banana verify
`sha256sum -c /path/to/family15-audio.sha256` **before** applying the zero
context lite-audio-clients.patch with patch -p1. Install the adjacent
front_audio.py mode 0755. Do not apply the patch to other revisions.
Rebuild the private image and extract the resulting root into TARGET.
Do not run these scripts against a live root or untrusted input.

* Run route-test.py and test-handoff.py with Python 3 as the root user
  inside the isolated build environment. The lock checks require UID 0.
* Run python3 -B check-audio-launch.py "$TARGET" against the extracted
  launchers. Repeat with the target Python interpreter under QEMU.
* In a scratch directory compile probe.c as ./probe with the target
  ARM64 compiler and -lasound. Export TARGET as an absolute path and
  run python3 -B /path/to/test-graph.py. Keep the working directory short
  for UNIX sockets. The printed temporary directory holds file-backed
  samples and logs. Inspect pipewire.log for xruns separately.

The graph test starts the target PipeWire and WirePlumber via qemu-aarch64,
substitutes a file sink, checks two shared streams, reserves direct playback
without starting an emulator, verifies both children exited and checks a
third stream after graph recovery. Each signal has 23040 signed samples.
No test establishes physical latency, amplifier behavior or real FPS.

# Duo audio lab

This directory is not installed by the public image build. Run
`python3 -B route-test.py` and `python3 -B test-perf.py` here for routing
fixtures and simulated CPU policy changes. No speaker or FPS is measured.

The Lite experiment keeps a single local playback sink open between clients.
It requires PipeWire, its ALSA plugin and WirePlumber. Preserve bananad UCM
ownership. Keep the physical ALSA config separate from the client config
to prevent recursion. The client ALSA config includes the upstream plugin
hooks and the generated client route. Set PIPEWIRE_RUNTIME_DIR to
/run/banana/front-audio and PIPEWIRE_CONFIG_DIR to /usr/share/pipewire.
Use front.conf and front-wp.conf for the isolated graph only. Check the
board and update family before starting front_audio.py. The private Lite
build checks /data/banana/front-audio.off at boot to skip the experiment.
Do not assume direct PCM users or Bluetooth follow the graph.

For each SM7750 board run
`python3 check-sm7750.py BOARD DTB STAGED_ROOT HiFi.conf --dtc PATH`
using the ARMADA reference in docs/DUO-FRONT-MILESTONE.md. Cross-check
each DTB against the opposite board and require rejection. The Plus model
also advertises the Duo fallback. Never select by substring. Output lists
expected PCM formats, not negotiated values. This checks DT declarations,
firmware presence and UCM device order only. It cannot verify mixer setup,
speaker protection, firmware provenance, board boot or amplifier behavior.
Do not install the Lite profile on SM7750.

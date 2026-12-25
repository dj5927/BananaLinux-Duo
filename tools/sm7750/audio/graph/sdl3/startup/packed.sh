#!/bin/bash
# Run inside a private mount namespace from a prepared startup or disconnect fixture.
set -euo pipefail
ulimit -c 0
ulimit -f 16384
r=$(mktemp -d)
mount -t squashfs -o ro,loop,nodev,nosuid "$1" "$r"
trap 'umount "$r";rmdir "$r"' EXIT
export PLUGIN="$r/usr/lib/banana/sm-audio-test/usr/lib/alsa-lib" SDL71_CANDIDATE=0 TEST_FRAMES=960
cmp "$2" "$r/usr/bin/banana-ui"
cmp "$3" "$PLUGIN/libasound_module_pcm_pipewire.so"
cmp "$4" "$r/usr/lib/banana/sm7750-ps2-test/libSDL3.so.0"
test ! -e "$r/etc/banana/update-enabled"
python3 -Bu graph.py "$r" "$r/usr/lib/banana/sm-audio-test" aligned --handoff --phase-trace --cold "$5"

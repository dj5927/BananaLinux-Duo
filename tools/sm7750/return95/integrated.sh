set -euo pipefail
ulimit -c 0
ulimit -f 16384
r=$(mktemp -d)
mount -t squashfs -o ro,loop,nodev,nosuid "$1" "$r"
trap 'umount "$r";rmdir "$r"' EXIT
export PLUGIN="$r/usr/lib/banana/sm-audio-test/usr/lib/alsa-lib" SDL71_CANDIDATE=0
python3 -Bu graph.py "$r" "$r/usr/lib/banana/sm-audio-test" aligned --handoff --phase-trace --cold "$2"

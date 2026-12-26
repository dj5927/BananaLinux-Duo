#!/bin/bash
set -euo pipefail
export audio170=$(dirname "$(realpath "$0")")
export lead=$audio170/../lead165
tmp=$(mktemp -d /dev/shm/tag170.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
export tagdir=$tmp
sed -e 's|^graph=.*|graph=$(realpath "$lead/../../sm7750/audio/graph")|' \
    -e '/^"\$CC" .*client.c/i python3 -B "$audio170/tag.py" "$graph/sdl3/client.c"' \
    -e 's|"$graph/sdl3/client.c" -lSDL3|tagged.c -lSDL3|' "$lead/../lite79/replay.sh" >"$tmp/replay.sh"
sed -e 's|^here=.*|here=$lead|;s/root-Lead165/root-Route170/' \
    -e 's|python3 -B "$here/apply.py" "$tmp/candidate/src"|&; python3 -B "$audio170/apply.py" "$tmp/candidate/src"|' \
    -e 's|"$here/../lite79/replay.sh"|"$tagdir/replay.sh"|' "$lead/graph.sh" >"$tmp/run"
unshare -m --propagation private bash "$tmp/run"

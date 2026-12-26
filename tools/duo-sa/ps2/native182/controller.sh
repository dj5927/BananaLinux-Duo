#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
testfile=$(mktemp /dev/shm/pad182.XXXXXXXX)
trap 'rm -f "$testfile"' EXIT
sed 's/sm169/sm182/g;s/Route170/Native182/g;s|^here=.*|here=$1|' "$here/../sdl175/run.sh" >"$testfile"
unshare -m --propagation private bash "$testfile" "$here/../sdl175"

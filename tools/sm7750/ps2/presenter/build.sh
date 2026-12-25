#!/bin/bash
set -euo pipefail
base=$(realpath "$1")
sm=$(realpath "$2")
sat=$(realpath "$3")
hud=$(realpath "$4")
here=$PWD
tmp=$(mktemp -d /dev/shm/ps2-sdl-XXXXXX)
trap 'rm -rf "$tmp"' EXIT
cp "$base/port.py" panel.py "$tmp/"
sed '/^python3 -B port.py$/a python3 -B panel.py' "$base/build.sh" >"$tmp/rebuild"
cd "$tmp"
bash rebuild "$sm" "$sat" "$hud"
cp -L sdl/build/.libs/libSDL2-2.0.so.0 "$here/libSDL2-2.0.so.0"

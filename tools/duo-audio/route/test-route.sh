#!/bin/bash
# Run the cross-built route-check harness in an isolated working directory.
set -eu
binary=$(realpath "$1")
target=$(realpath "$2")
assets=$(realpath "$3")
test -r "$assets/rnds/sounds/scroll.wav"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
mkdir "$tmp/ui"
ln -s "$assets" "$tmp/ui/assets"
cd "$tmp/ui"
timeout 20 qemu-aarch64 -L "$target" -E ALSA_CONFIG_PATH=../probe-route "$binary" 2>../trace || {
    cat ../trace
    exit 1
}
grep 'prime config_ms=.*rc=0' ../trace
grep 'premature=0 ready=1' ../trace

#!/bin/bash
set -eu
here=$(realpath "$(dirname "$0")")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/root/run/banana"
chown 1000:1000 "$tmp/root/run/banana"
g++ -std=c++17 -O2 -Wall -Werror -Iengine -Iui/src -I"$1/src/platform/sdl" "$here/test-parent.cpp" -o "$tmp/test"
"$tmp/test" "$tmp/root"

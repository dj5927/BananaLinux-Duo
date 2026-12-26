#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
args=(-O2 -Wall -Werror -std=c++17 -I"$here/../.." "$here/options.cpp")
g++ "${args[@]}" -o "$tmp/menu"
../lite-734*/work/out/host/bin/aarch64-linux-g++ -static "${args[@]}" -o "$tmp/menu.arm"
"$tmp/menu" >"$tmp/options"
qemu-aarch64 -cpu cortex-a53 "$tmp/menu.arm" >"$tmp/arm"
cmp "$tmp/options" "$tmp/arm"
python3 -IB "$here/check.py" "$tmp/options"

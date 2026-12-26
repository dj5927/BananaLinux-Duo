#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
args=(-std=c++17 -O2 -Wall -Wextra -Werror "$here/test.cpp")
g++ "${args[@]}" -fsanitize=undefined,address -fno-sanitize-recover=all -no-pie -o "$tmp/native"
"$tmp/native"
../sm-full-sa-local-lock-v3-plan*/out/host/bin/aarch64-linux-g++ "${args[@]}" -static -o "$tmp/arm"
qemu-aarch64 "$tmp/arm"

#!/bin/bash
# Run as root inside an isolated mount namespace, never on a device.
set -eu
umask 022
v=$(realpath "$(dirname "$0")")
tmp=$(mktemp -d)
mkdir -p "$tmp/root"/{etc/banana,proc,run}
mount --bind /proc "$tmp/root/proc"
trap 'umount "$tmp/root/proc" && rm -rf "$tmp"' EXIT
gcc -Wall -Wextra -Werror "$v/test-offline.c" -o "$tmp/offline"
"$tmp/offline" "$tmp/root"
"$1/bin/aarch64-linux-g++" -std=c++17 -static "$v/test-control.cpp" -o "$tmp/control"
qemu-aarch64 "$tmp/control"

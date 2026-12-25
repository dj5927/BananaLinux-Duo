#!/bin/bash
set -euo pipefail
root=$(realpath "$1")
for lib in "$root/usr/lib/banana/sm7750-ps2-test" "$PWD/candidate";do
    qemu-aarch64 -cpu cortex-a53 -L "$root" -E LD_LIBRARY_PATH="$lib:$root/usr/lib/banana/sm-audio-test/usr/lib:$root/usr/lib:$root/lib" "$root/lib/ld-linux-aarch64.so.1" --list ./client |grep -F "libSDL3.so.0 => $lib/libSDL3.so.0 "
    sha256sum "$lib/libSDL3.so.0"
done

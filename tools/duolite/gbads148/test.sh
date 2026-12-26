#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
board=$(realpath "$here/../../../buildroot/board/duolite")
cache=/mnt/g/Duo-Front-raw-cache18
host=$(realpath ../lite-985*/work/out/host)
sys=$host/aarch64-buildroot-linux-gnu/sysroot
tmp=$(mktemp -d /dev/shm/gba148.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
unsquashfs -cat "$cache/root-Clock147.squashfs" usr/libexec/banana/run-gbads-lite >"$tmp/old"
cp "$tmp/old" "$tmp/run-gbads-lite"
python3 -B "$here/apply.py" "$tmp/run-gbads-lite"
python3 -B "$here/fields.py" "$tmp/old" "$tmp/run-gbads-lite"
(cd "$tmp";sha256sum run-gbads-lite)
for gen in 1 2147483647 2147483648 4294967295;do
    sed "s/const uint32_t gen=1901;/const uint32_t gen=${gen}u;assert(gbads_parse_uint(\"${gen}\")==gen);/" "$board/test-gbads-lower-transport.c" >"$tmp/test.c"
    grep -q "gen=${gen}u;" "$tmp/test.c"
    "$host/bin/aarch64-linux-gcc" -O2 -I"$board" -I"$sys/usr/include/SDL2" "$tmp/test.c" -o "$tmp/test" -lSDL2
    timeout 20 qemu-aarch64 -L "$sys" "$tmp/test"
    echo "PASS transport $gen"
done
"$host/bin/aarch64-linux-gcc" -O2 -I"$board" -I"$sys/usr/include/SDL2" "$here/roundtrip.c" -o "$tmp/roundtrip" -lSDL2
timeout 35 env -i PATH="$PATH" qemu-aarch64 -L "$sys" "$tmp/roundtrip"

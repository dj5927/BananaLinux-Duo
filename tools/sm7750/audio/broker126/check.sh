#!/bin/bash
# Use a private mount namespace with trusted, local Lab125 inputs.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d)
mkdir "$tmp/root"
trap 'if mountpoint -q "$tmp/root"; then umount "$tmp/root"; fi; rm -rf "$tmp"' EXIT
flags=(-std=gnu11 -Wall -Wextra -Werror -O2 -fPIC -shared)
gcc "${flags[@]}" "$here/monitor.c" -o "$tmp/native.so"
gcc "${flags[@]}" "$here/fake.c" -o "$tmp/mock.so"
FAKE_LIBRARY="$tmp/mock.so" timeout 30 python3 -B "$here/test.py"
"$CC" "${flags[@]}" "$here/monitor.c" -o "$tmp/arm.so"
"$CC" "${flags[@]}" "$here/fake.c" -o "$tmp/mock-arm.so"
for slot in A B;do
    echo "Checking $slot"
    mount -t squashfs -o ro,nodev,nosuid,loop "sm125/$slot.sqfs" "$tmp/root"
    bash "$here/../jack119/test.sh" "$tmp/root"
    bash "$here/../graph/eliza109/test-virtual.sh" "$tmp/root"
    export FAKE_LIBRARY="$tmp/mock-arm.so"
    PYTHONHOME="$tmp/root/usr" timeout 90 qemu-aarch64 -L "$tmp/root" "$tmp/root/usr/bin/python3.14" -B "$here/test.py"
    PYTHONHOME="$tmp/root/usr" timeout 90 qemu-aarch64 -L "$tmp/root" "$tmp/root/usr/bin/python3.14" -B -c 'import ctypes,sys;ctypes.CDLL(sys.argv[1]).eliza_next' "$tmp/arm.so"
    umount "$tmp/root"
done
echo PASS126

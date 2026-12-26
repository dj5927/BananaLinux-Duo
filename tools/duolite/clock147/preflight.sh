#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/clock147.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
for file in usr/libexec/banana/{duolite-clock,wifi} etc/init.d/{rcK,rcS};do
    mkdir -p "$tmp/root/$(dirname "$file")"
    unsquashfs -cat /mnt/g/Duo-Front-raw-cache18/root-Release145.squashfs "$file" >"$tmp/root/$file"
done
python3 -B "$here/apply.py" "$tmp/root"
sh -n "$tmp/root/usr/libexec/banana/wifi"
sh -n "$tmp/root/etc/init.d/rcK"
python3 -B "$here/test.py" "$tmp/root" "$tmp/test"
(cd "$tmp/root";sha256sum ./usr/libexec/banana/{duolite-clock,wifi} ./etc/init.d/rcK)

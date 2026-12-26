#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d)
mkdir "$tmp/root"
trap 'if mountpoint -q "$tmp/root";then umount "$tmp/root" || exit 1;fi;rm -rf "$tmp"' EXIT
mount -t squashfs -o loop,ro,nodev,nosuid "$1" "$tmp/root"
cp -a lite129/qa-ota "$tmp/qa"
python3 -B "$here/apply.py" "$tmp/qa/duolite-leaf-online"
if [[ ${2:-} == installed ]];then
    cmp "$tmp/root/usr/libexec/banana/duolite-leaf-online" "$tmp/qa/duolite-leaf-online"
fi
python3 -B "$here/test.py" "$tmp/qa"
python3 -B "$tmp/qa/test-direct-prebuilt-root.py"
PYTHONHOME="$tmp/root/usr" qemu-aarch64 -L "$tmp/root" "$tmp/root/usr/bin/python3.14" -B "$here/test.py" "$tmp/qa"

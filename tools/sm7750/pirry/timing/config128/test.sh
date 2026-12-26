#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
tmp=$(mktemp -d)
trap 'if mountpoint -q "$tmp";then umount "$tmp";fi;rmdir "$tmp"' EXIT
for target in lite shared;do
    image=sm125/A.sqfs
    if [[ $target == lite ]];then image=/mnt/g/Duo-Front-raw-cache18/root-Priority127.squashfs;fi
    mount -t squashfs -o ro,nodev,nosuid,loop "$image" "$tmp"
    python3 -B "$here/test.py" "$tmp" "$PWD/sat128/$target"
    umount "$tmp"
done

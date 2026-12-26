#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/arcade140.XXXXXXXX)
root=$tmp/root
mkdir "$root" "$tmp"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid /mnt/g/Duo-Front-raw-cache18/root-Face138.squashfs "$tmp/base"
trap 'if mountpoint -q "$root";then umount "$root" || exit 1;fi;umount "$tmp/base" && rm -rf "$tmp"' EXIT
mount -t overlay overlay -o "lowerdir=$tmp/base,upperdir=$tmp/upper,workdir=$tmp/work" "$root"
python3 -B "$here/stage.py" "$root"
for f in run-bananafront run-retroarch duolite-launch-hardware;do sh -n "$root/usr/libexec/banana/$f";done
(cd "$tmp/upper";find . -type f |LC_ALL=C sort |xargs sha256sum)
cp -a "$tmp/upper" portrait140/overlay

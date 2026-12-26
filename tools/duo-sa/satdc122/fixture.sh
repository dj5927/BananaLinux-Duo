#!/bin/bash
# Run in an isolated mount namespace with trusted read-only inputs.
set -euo pipefail
here=$(realpath "$(dirname "$0")")
tmp=$(mktemp -d /dev/shm/satdc122-XXXXXX)
mkdir "$tmp"/{base,root,upper,work}
trap 'for d in root base;do if mountpoint -q "$tmp/$d";then umount "$tmp/$d" || exit 1;fi;done;rm -rf "$tmp"' EXIT
mount -t squashfs -o loop,ro,nodev,nosuid "$2" "$tmp/base"
mount -t overlay overlay -o "lowerdir=$tmp/base,upperdir=$tmp/upper,workdir=$tmp/work" "$tmp/root"
python3 -B "$here/stage.py" "$1" "$tmp/root" "$3"
bash "$here/check.sh" "$1" "$tmp/root" "$tmp/base" "$3"

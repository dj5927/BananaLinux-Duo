#!/bin/bash
set -euo pipefail
export TMPDIR=/dev/shm
cache=$C
if [[ $1 == lite ]];then
    test ! -e "$C/root-Pair123.squashfs"
    image=$C/root-Perf122.squashfs
else
    test "$1" = sm
    test ! -e "$C/Lab123.sqfs"
    image=B.sqfs
fi
work=$(mktemp -d)
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$image" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
python3 -B "$Y/stage.py" root "$1" "$E"
cmp "$work/base/usr/bin/banana-ui" root/usr/bin/banana-ui
if [[ $1 == lite ]];then
    cmp "$E/lite2/armsx2-sdl" root/usr/lib/banana/owner-gpu-test/armsx2/armsx2-sdl
    bash qa.sh root >qa2.log 2>&1
    bash image.sh >image.log 2>&1
else
    cmp "$E/sm2/armsx2-sdl" root/usr/lib/banana/sm7750-ps2-test/armsx2/armsx2-sdl
    source pack.sh
fi

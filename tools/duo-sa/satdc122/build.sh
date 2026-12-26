#!/bin/bash
set -euo pipefail
export TMPDIR=/dev/shm
cache=$C
if [[ $1 == lite ]];then
    test ! -e "$cache/root-Perf122.squashfs"
    image=$cache/root-Pad121.squashfs
else
    test "$1" = sm
    test ! -e "$cache/Lab122.sqfs"
    image=B.sqfs
fi
work=$(mktemp -d)
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$image" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
python3 -B "$X/stage.py" "$1" root ../perf-satdc
bash "$X/check.sh" "$1" root "$work/base" ../perf-satdc
if [[ $1 == lite ]];then
    cmp ../pad121/banana-ui root/usr/bin/banana-ui
    bash qa.sh root >qa2.log 2>&1
    bash image.sh >image.log 2>&1
else
    cmp ../sm121/direct root/usr/bin/banana-ui
    lib=root/usr/libexec/banana
    cmp "$lib/run-flycast" "$P/tools/sm7750/dc116/worker.py"
    cmp "$lib/sm7750/dc/worker.py" "$P/tools/sm7750/dc116/worker.py"
    prev="$P/tools/sm7750/dc115"
    python3 -B "$prev/test-route.py" root ../sm121/ui/src
    bash "$prev/test-entry.sh" "$PWD/root"
    bash "$prev/library.sh" "$PWD/root" "$work/scan"
    mkdir "$work/test"
    PYTHONHOME="$PWD/root/usr" qemu-aarch64 -L "$PWD/root" "$PWD/root/usr/bin/python3.14" -B "$prev/test-profile.py" "$PWD/root" "$work/test"
    source pack.sh
fi

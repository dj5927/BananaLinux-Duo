#!/bin/bash
# Run with unshare -m --propagation private from the build workspace.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
work=$(mktemp -d)
mkdir "$work/root"
trap 'if mountpoint -q "$work/root";then umount "$work/root" || exit 1;fi;rm -rf "$work"' EXIT
for target in lite; do
    img=sm129/A.sqfs
    if [[ $target == lite ]];then img=/mnt/g/Duo-Front-raw-cache18/root-Retry130.squashfs;fi
    T=$work/root
    mount -t squashfs -o ro,nodev,nosuid,loop "$img" "$T"
    python3 -B "$here/../../../sm7750/pirry/timing/config128/test.py" "$T" "$PWD/sat128/$target"
    if [[ $target == lite ]];then
        for lang in ko en;do
            out="$work/dashboard-$lang"
            mkdir -p "$out/data" "$out/roms"
            echo "language = $lang" > "$out/data/settings.conf"
            qemu-aarch64 -L "$T" "$T/usr/bin/banana-ui" --assets "$T/usr/share/banana/rnds" \
                --banana "$T/usr/share/banana/banana" --systems "$T/etc/banana/systems.conf" \
                --roms "$out/roms" --data "$out/data" --headless "$out/" \
                --script owner-dashboard-check --size 1280x960
            test "$(find "$out" -maxdepth 1 -name '*.png' |wc -l)" = 35
            for picture in "$out"/*.png; do
                cmp "$picture" "inspect106/mode-hat-$lang/$(basename "$picture")"
            done
            echo "PASS installed $lang dashboard 35 frames"
        done
    fi
    umount "$T"
done
bash "$here/../../../sm7750/ps2/home93.sh" sm129/A.sqfs sm129/direct

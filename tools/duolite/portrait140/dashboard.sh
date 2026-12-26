#!/bin/bash
# Run under unshare -m --propagation private from the prepared build workspace.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
focus=$(realpath "$here/../../duo-sa/focus131")
work=$(mktemp -d /dev/shm/dashboard140.XXXXXXXX)
root=$work/root
mkdir "$root"
trap 'if mountpoint -q "$root";then umount "$root" || exit 1;fi;rm -rf "$work"' EXIT
mount -t squashfs -o ro,nodev,nosuid,loop /mnt/g/Duo-Front-raw-cache18/root-Arcade140.squashfs "$root"
python3 -B "$here/../../sm7750/pirry/timing/config128/test.py" "$root" "$PWD/sat128/lite"
for lang in ko en; do
    out="$work/$lang"
    mkdir -p "$out/data" "$out/roms"
    echo "language = $lang" > "$out/data/settings.conf"
    qemu-aarch64 -L "$root" "$root/usr/bin/banana-ui" --assets "$root/usr/share/banana/rnds" \
        --banana "$root/usr/share/banana/banana" --systems "$root/etc/banana/systems.conf" \
        --roms "$out/roms" --data "$out/data" --headless "$out/" \
        --script owner-dashboard-check --size 1280x960
    test "$(find "$out" -maxdepth 1 -name '*.png' |wc -l)" = 35
    python3 -B "$focus/frames.py" "$out" "inspect106/mode-hat-$lang"
    echo "PASS installed 140 $lang dashboard 35 frames"
done

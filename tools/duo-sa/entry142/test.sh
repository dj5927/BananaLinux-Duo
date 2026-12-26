#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
ulimit -c 0
case "$1" in old|fixed) ;; *) exit 1;;esac
root=$tmp/root
mkdir "$root"
mount -t squashfs -o ro,loop,nosuid,nodev /mnt/g/Duo-Front-raw-cache18/root-Start141.squashfs "$root"
trap 'if mountpoint -q "$root";then umount "$root" || exit 1;fi;rm -rf "$tmp"' EXIT
for lang in ko en;do
    out=$tmp/$lang
    mkdir -p "$out/data" "$out/roms"
    echo "language = $lang" >"$out/data/settings.conf"
    qemu-aarch64 -L "$root" "ui142/$1/banana-ui" --assets "$root/usr/share/banana/rnds" \
        --banana "$root/usr/share/banana/banana" --systems "$root/etc/banana/systems.conf" \
        --roms "$out/roms" --data "$out/data" --headless "$out/" --script selection-check --size 1280x960
    grep -E "ps2_resolution.*1\.5" "$out/data/rpg-per-game.conf"
done
umount "$root"
echo PASS-LITE

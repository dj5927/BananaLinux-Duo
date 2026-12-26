#!/bin/bash
set -euo pipefail
export TMPDIR=/dev/shm
u=$(realpath "$(dirname "$0")/..")
out=$(realpath -m "$1")
mkdir "$out"
dtc=$(realpath ../lite-734*/work/out/host/bin/dtc)
identity=$(realpath ../sm7750-private-firmware-views*/private-views-identity-only-receipt.json)
fat=/mnt/g/Duo-Front-raw-cache18/Lab169.fat
tmp=$(mktemp -d)
root=$tmp/newroot
mkdir "$root"
trap 'if mountpoint -q "$root";then umount -R "$root" || exit 1;fi;rm -rf "$tmp"' EXIT
models=(retroid-duo-lite-plus retroid-duo)
for id in 0 1;do
    model=${models[$id]}
    mcopy -i "$fat" "::/dtbs/qcom/sm7750-retroidpocket-${model#retroid-}.dtb" "$tmp/$id"
    cmp "$tmp/$id" ../sm7750-*retry1*/esp-readback/"$id"
done
for slot in A B;do
    sq=sm169/$slot.sqfs
    mount -t squashfs -o ro,nodev,nosuid,loop "$sq" "$root"
    python3 -B "$u/audit.py" "$root" "$dtc" "$tmp/0" "$tmp/1" >"$out/$slot.json"
    umount "$root"
    for id in 0 1;do
        echo "Slot $slot ${models[$id]}"
        mount -t squashfs -o ro,nodev,nosuid,loop "$sq" "$root"
        unshare --pid --fork ./sm-preload28/bind "$tmp" "${models[$id]}"
        python3 -B "$u/offline.py" "$root" "$tmp/$id" "$dtc" "$identity" "$out/$slot.json"
        bash "$u/test-eliza.sh" "$root" --playback-only
        umount -R "$root"
    done
done
python3 -B "$u/audit172/summary.py" "$out"

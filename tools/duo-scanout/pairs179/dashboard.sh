#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
entry=$here/../../duo-sa/entry142
tmp=$(mktemp -d /dev/shm/dashboard179.XXXXXXXX)
mkdir "$tmp/root"
root=$tmp/root
trap 'if mountpoint -q "$root";then umount "$root" || exit 1;fi;rm -rf "$tmp"' EXIT
sed -n '/^    qemu-aarch64/,/^        --script/p' "$entry/dashboard.sh" |sed 's|${UI142:-ui142/banana-ui}|$root/usr/bin/banana-ui|' >"$tmp/render"
grep -q owner-dashboard-check "$tmp/render"
for label in Resume177 Pairs179;do
    mount -t squashfs -o ro,nodev,nosuid,loop "/mnt/g/Duo-Front-raw-cache18/root-$label.squashfs" "$root"
    python3 -B "$here/../../sm7750/pirry/timing/config128/test.py" "$root" "$PWD/sat128/lite"
    for lang in ko en;do
        out="$tmp/$label-$lang"
        mkdir -p "$out/data" "$out/roms"
        echo "language = $lang" > "$out/data/settings.conf"
        source "$tmp/render"
        test "$(find "$out" -maxdepth 1 -name '*.png' |wc -l)" = 35
        (cd "$out";sha256sum *.png) >"$out/frames"
        if [[ $label == Pairs179 ]];then
            diff -u "$tmp/Resume177-$lang/frames" "$out/frames"
            echo "PASS $lang 35 frames identical 177 and 179"
        else
            for file in "$out"/*.png;do
                if ! cmp -s "$file" "inspect106/mode-hat-$lang/${file##*/}";then echo "106 to 177 $lang ${file##*/}";fi
            done
        fi
    done
    umount "$root"
done

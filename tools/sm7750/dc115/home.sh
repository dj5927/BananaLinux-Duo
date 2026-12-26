#!/usr/bin/env bash
# Run only with a trusted Lab115 squashfs and a matching private direct UI.
export TMPDIR=/dev/shm
set -euo pipefail
ulimit -c 0
image=$(realpath "${1:?supply Lab115.sqfs}")
test -f "$image"
if [[ ${3:-} != --private ]]; then
    for model in retroid-duo retroid-duo-lite-plus; do
        export BANANA_BOARD=$model uuid=42453331-03
        if [[ $model == retroid-duo-lite-plus ]]; then uuid=42453332-03; fi
        echo "$model"
        export HOST_MNT_NS=$(readlink /proc/self/ns/mnt)
        unshare --mount --propagation private bash "$0" "$image" "$2" --private
    done
    exit 0
fi
[[ $(readlink /proc/self/ns/mnt) != "${HOST_MNT_NS:?private mount namespace required}" ]]
tmp=$(mktemp -d)
root=$tmp/root
work=$tmp/work
mkdir "$root" "$work"
cleanup() {
    umount "$root/proc" || :; umount "$root/run" || :
    if mountpoint -q "$root/mnt"; then umount "$root/mnt" || return 1; fi
    if mountpoint -q "$root"; then umount "$root" || return 1; fi
    rm -rf -- "$tmp"
}
trap cleanup EXIT
mount -t squashfs -o ro,nodev,nosuid,loop "$image" "$root"
test -d "$root/mnt" && test ! -L "$root/mnt"
mount --bind "$work" "$root/mnt"
# Use a private host loader so faccessat and statvfs see the actual image.
qemu=$(command -v qemu-aarch64)
cp -L "$qemu" /lib64/ld-linux-x86-64.so.2 /lib/x86_64-linux-gnu/libgcc_s.so.1 "$work/"
while read -r lib; do cp -L "$lib" "$work/"; done < <(ldd "$qemu" | awk '/=> \//{print $3}')
mkdir "$tmp/proc" "$tmp/run"
mount --bind "$tmp/proc" "$root/proc"
mount --bind "$tmp/run" "$root/run"
cp -L "$2" "$work/ui"
printf "ro banana.sm7750.beta3-owner-test=1 banana.sm7750.board=%s root=PARTUUID=%s\n" "$BANANA_BOARD" "$uuid" >"$tmp/proc/cmdline"
printf "sm7750-owner-test-v1 %s %s\n" "$BANANA_BOARD" "$uuid" >"$tmp/run/banana-sm7750-owner-test"
chmod 444 "$tmp/run/banana-sm7750-owner-test"
for lang in ko en; do
    for id in dreamcast scummvm; do
        out=$work/$lang-$id
        mkdir -p "$out/data" "$out/roms/$id"
        ext=chd
        if [[ "$id" == scummvm ]]; then ext=scummvm; fi
        touch "$out/roms/$id/한글.$ext"
        echo "language = $lang" > "$out/data/settings.conf"
        ui() {
            chroot "$root" /mnt/ld-linux-x86-64.so.2 --library-path /mnt /mnt/qemu-aarch64 /mnt/ui \
                --assets /usr/share/banana/rnds --banana /usr/share/banana/banana \
                --systems /etc/banana/systems.conf --roms "/mnt/$lang-$id/roms" --data "/mnt/$lang-$id/data" \
                --headless "/mnt/$lang-$id/" --script "homeid $id; press x; $1; press b" --size 1280x960
        }
        path=$out/data/emulator-defaults.conf
        if [[ "$id" == dreamcast ]]; then
            ui 'shot home; press right; press down; press right; press down; press right; press down; press right; shot changed'
            diff -u - "$path" <<'CONF'
dreamcast.resolution = 1
dreamcast.frameskip = 0
dreamcast.vsync = on
dreamcast.fps = on
CONF
            ui 'shot reloaded; press right'
            grep -Fxq 'dreamcast.resolution = 2' "$path"
        else
            ui 'shot home; press right; press down; press right; press down; press right; shot changed'
            diff -u - "$path" <<'CONF'
scummvm.aspect = on
scummvm.filtering = on
scummvm.subtitles = on
CONF
            ui 'shot reloaded; press right'
            grep -Fxq 'scummvm.aspect = off' "$path"
        fi
        for name in home changed reloaded; do test -s "$out/$name-bot.png"; done
        echo "PASS $BANANA_BOARD $lang $id home, saved choices and restart"
    done
done

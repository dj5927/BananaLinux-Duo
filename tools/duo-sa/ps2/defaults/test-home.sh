#!/usr/bin/env bash
# Trusted Lite SquashFS only. Run in an isolated Linux build VM.
set -euo pipefail
ulimit -c 0
image=$(realpath "${1:?supply a Lite SquashFS file}")
test -f "$image"
if [[ ${2:-} != --private ]]; then
    exec unshare --mount --propagation private bash "$0" "$image" --private
fi
tmp=$(mktemp -d)
root=$tmp/root
work=$tmp/work
mkdir "$root" "$work"
cleanup() {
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
for lang in ko en; do
    out=$work/$lang
    mkdir -p "$out/data" "$out/roms/ps2"
    echo "language = $lang" > "$out/data/settings.conf"
    ui() {
        chroot "$root" /mnt/ld-linux-x86-64.so.2 --library-path /mnt /mnt/qemu-aarch64 /usr/bin/banana-ui \
            --assets /usr/share/banana/rnds --banana /usr/share/banana/banana \
            --systems /etc/banana/systems.conf --roms "/mnt/$lang/roms" \
            --data "/mnt/$lang/data" --headless "/mnt/$lang/" --size 1280x960 --script "$1"
    }
    ui 'homeid ps2; press x; shot home; press down; press right; press right; press down; press right; press right; press down; press right; press right; press down; press right; shot changed; press b'
    diff -u - "$out/data/emulator-defaults.conf" <<'CONF'
ps2.ps2_resolution = 1.5
ps2.ee_cycle_rate = -1
ps2.ee_cycle_skip = 1
ps2.turbo_speed = 1.5
CONF
    ui 'homeid ps2; press x; shot reloaded; press down; press right; press b'
    grep -Fxq 'ps2.ps2_resolution = 2' "$out/data/emulator-defaults.conf"
    for name in home changed reloaded; do test -s "$out/$name-bot.png"; done
    echo "PASS $lang PS2 home navigation, persisted options and restart"
done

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
    script=""
    for system in psp dreamcast saturn ps2; do
        script+="homeid $system; press x; shot $system-base; "
        for row in 1 2 3 4; do
            script+="press down; press right; "
            if [[ $system != saturn ]]; then script+="press right; "; fi
        done
        script+="shot $system-changed; press b; "
    done
    ui "$script"
    python3 -B "$(dirname "$0")/test-reader.py" "$root" "$out/data/emulator-defaults.conf"
    echo "PASS $lang home navigation and launcher settings"
done
cmp "$work/ko/data/emulator-defaults.conf" "$work/en/data/emulator-defaults.conf"

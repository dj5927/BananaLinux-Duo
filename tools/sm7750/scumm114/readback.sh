#!/bin/bash
# Run with unshare -m --propagation private, as root on the build host.
set -euo pipefail
v=$(realpath "$(dirname "$0")")
work=$(mktemp -d)
mkdir "$work/root"
mount -t squashfs -o loop,ro,nosuid,nodev "$1" "$work/root"
trap 'umount "$work/root" && rm -rf "$work"' EXIT
r=$work/root
cmp "$r/usr/bin/banana-ui" "$3"
test -d "$r/usr/share/licenses/banana-scummvm"
test -f "$r/usr/share/scummvm/achievements.dat"
bash "$v/check.sh" "$r" "$2" "$work/scan"
PYTHONHOME="$r/usr" qemu-aarch64 -L "$r" "$r/usr/bin/python3.14" -B "$r/usr/libexec/banana/sa-settings-scummvm.py" get --system scummvm --data "$work" --game "$work/fixture.scummvm" --key aspect
qemu-aarch64 -L "$r" -E LD_LIBRARY_PATH=/usr/lib/banana/sm7750-saturn-test "$r/usr/bin/scummvm" --list-engines >"$work/engines"
grep -E '^scumm[[:space:]]' "$work/engines"
echo READBACK114-PASS

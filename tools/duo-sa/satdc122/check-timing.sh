#!/bin/bash
# Run in a private mount namespace, with trusted local SquashFS roots only.
set -euo pipefail
here=$(realpath "$(dirname "$0")")
work=$(mktemp -d)
mkdir "$work/root"
trap 'if mountpoint -q "$work/root";then umount "$work/root" || exit 1;fi;rm -rf "$work"' EXIT
source_test=$here/../../sm7750/pirry/timing/pack113/test-packed.py
test "$(grep -c '0.8.0.113-beta7' "$source_test")" = 1
sed 's/0\.8\.0\.113-beta7/0.8.0.122-beta7/' "$source_test" >"$work/test.py"
for image in "$@";do
    r=$work/root
    mount -t squashfs -o loop,ro,nodev,nosuid "$image" "$r"
    python3 -B "$work/test.py" "$r"
    PYTHONHOME="$r/usr" qemu-aarch64 -L "$r" "$r/usr/bin/python3.14" -B "$work/test.py" "$r"
    umount "$r"
done

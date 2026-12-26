#!/bin/bash
# Run only in an isolated mount namespace inside the build workspace.
set -euo pipefail
v=$(realpath "$(dirname "$0")")
t=$(mktemp -d)
root=$t/root
mkdir "$root"
mount -t squashfs -o loop,ro,nodev,nosuid A.sqfs "$root"
trap 'umount "$root" && rm -rf "$t"' EXIT
cmp "$root/usr/bin/banana-ui" direct2
cmp "$root/usr/libexec/banana/run-flycast" "$v/run-flycast"
lib=/usr/lib/banana/sm7750-flycast-test
cmp "$root$lib/flycast" final/flycast
qemu-aarch64 -L "$root" -E LD_LIBRARY_PATH="$lib" "$root/lib/ld-linux-aarch64.so.1" --list "$root$lib/flycast" >"$t/loader"
for dep in libSDL2-2.0.so.0 libzip.so.5 libzstd.so.1;do
    grep -F "$dep => $lib/$dep " "$t/loader"
done
for n in 65 66;do
    strings "boot/init23-$n.arm" >"$t/init"
    grep -Fx '/run/banana-dc-net' "$t/init"
done
bash "$v/check.sh" "$root" ui/src "$t/scan"
echo READBACK115-PASS

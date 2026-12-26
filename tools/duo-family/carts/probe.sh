#!/bin/bash
set -eu
root=$(realpath "$1")
ui=$(realpath "$2")
out=$3
test ! -e "$out"
mkdir -p "$out/data" "$out/roms/nes"
printf 'language = ko\ntheme = carts\n' >"$out/data/settings.conf"
touch "$out/roms/nes/Fixture.nes"
BANANA_BOARD="$4" timeout 110 qemu-aarch64 -cpu cortex-a53 -L "$root" "$ui" --assets "$root/usr/share/banana/rnds" --banana "$root/usr/share/banana/banana" --systems "$root/etc/banana/systems.conf" --roms "$out/roms" --data "$out/data" --headless "$out/" --script 'games nes; lib nes 0; wait 500; press a; wait 120; shot early; wait 239; press b; shot late; wait 1; press b' --size 640x480 >"$out/log" 2>&1
cat "$out/log"
test "$(grep -c 'press b: unused, view 2' "$out/log")" = 1
test "$(grep -c 'press b: used, view 0' "$out/log")" = 1
test "$(grep -c 'launch 0: .*Fixture.nes (system nes)' "$out/log")" = 1
for panel in top bot;do
    test -s "$out/early-$panel.png" && test -s "$out/late-$panel.png" || exit 1
    if cmp -s "$out/early-$panel.png" "$out/late-$panel.png";then exit 1;fi
done

#!/bin/bash
set -euo pipefail
ulimit -c 0
root=$(realpath "$1")
dest=$(realpath -m "$2")
mkdir "$dest"
for m in retroid-duo retroid-duo-lite-plus;do
 for lang in ko en;do
  out="$dest/$m-$lang"
  mkdir -p "$out/roms/saturn" "$out/roms/nes" "$out/data"
  echo "language = $lang" >"$out/data/settings.conf"
  touch "$out/roms/saturn/한글 게임.chd" "$out/roms/saturn/Fixture.iso" "$out/roms/saturn/Hidden.txt" "$out/roms/nes/Example.nes"
  BANANA_BOARD="$m" timeout 80 qemu-aarch64 -cpu cortex-a53 -L "$root" "$root/usr/bin/banana-ui" --assets "$root/usr/share/banana/rnds" --banana "$root/usr/share/banana/banana" --systems "$root/etc/banana/systems.conf" --roms "$out/roms" --data "$out/data" --headless "$out/" --script 'games saturn; games nes; lib saturn 0; romlist; shot list' --size 1280x960 >"$out/log" 2>&1
  grep -F 'games saturn:' "$out/log" |grep -F '한글 게임.chd'|grep -F 'Fixture.iso'
  grep -F 'games nes:' "$out/log" |grep -F Example.nes
  if grep -Fq Hidden.txt "$out/log";then exit 1;fi
  echo "PASS $m $lang"
 done
done

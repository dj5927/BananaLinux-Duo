#!/bin/bash
set -euo pipefail
ulimit -c 0
root=$(realpath "$1")
dest=$(realpath -m "$2")
mkdir "$dest"
for m in retroid-duo retroid-duo-lite-plus;do
 for lang in ko en;do
  out="$dest/$m-$lang"
  mkdir -p "$out/roms/ps2" "$out/roms/nes" "$out/data"
  mkdir -p "$out/roms/psp"; touch "$out/roms/psp/테스트.cso" "$out/roms/psp/Disc.iso" "$out/roms/psp/Hidden.txt"
  mkdir -p "$out/roms/scummvm";touch "$out/roms/scummvm/한글 게임.scummvm" "$out/roms/scummvm/Example.SCUMMVM" "$out/roms/scummvm/Hidden.txt"
  echo "language = $lang" >"$out/data/settings.conf"
  touch "$out/roms/ps2/한글 게임.chd" "$out/roms/ps2/Fixture.iso" "$out/roms/ps2/Hidden.txt" "$out/roms/nes/Example.nes"
  mkdir -p "$out/roms/pc98" "$out/roms/pcenginecd"
  touch "$out/roms/pc98/한글.HDI" "$out/roms/pc98/Other.D88" "$out/roms/pc98/Hidden.dup" "$out/roms/pcenginecd/한글.ISO" "$out/roms/pcenginecd/Disc.chd" "$out/roms/pcenginecd/Hidden.pce"
  BANANA_BOARD="$m" timeout 80 qemu-aarch64 -cpu cortex-a53 -L "$root" "$root/usr/bin/banana-ui" --assets "$root/usr/share/banana/rnds" --banana "$root/usr/share/banana/banana" --systems "$root/etc/banana/systems.conf" --roms "$out/roms" --data "$out/data" --headless "$out/" --script 'games scummvm; games psp; games pc98; games pcenginecd; games ps2; games nes; lib ps2 0; romlist; shot list' --size 1280x960 >"$out/log" 2>&1
  grep -F "games scummvm:" "$out/log" |grep -F "한글 게임.scummvm" |grep -F Example.SCUMMVM
  grep -F 'games ps2:' "$out/log" |grep -F '한글 게임.chd'|grep -F 'Fixture.iso'
  grep -F "games psp:" "$out/log" |grep -F 테스트.cso |grep -F Disc.iso
  grep -F 'games nes:' "$out/log" |grep -F Example.nes
  grep -F "games pc98:" "$out/log" | grep -F 한글.HDI | grep -F Other.D88
  grep -F "games pcenginecd:" "$out/log" | grep -F 한글.ISO | grep -F Disc.chd
  if grep -Eq "Hidden\.(dup|pce)" "$out/log";then exit 1;fi
  if grep -Fq Hidden.txt "$out/log";then exit 1;fi
  echo "PASS $m $lang"
 done
done

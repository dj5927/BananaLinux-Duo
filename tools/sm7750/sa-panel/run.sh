#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
root=$(realpath "$1")
bin=$(realpath "$2")
ref=$(realpath "$3")
dest=$(realpath -m "$4")
here=$(dirname "$(realpath "$0")")
mkdir "$dest"
for model in retroid-duo retroid-duo-lite-plus;do
 for lang in ko en;do
  out="$dest/$model-$lang"
  mkdir -p "$out/data" "$out/roms"
  echo "language = $lang" > "$out/data/settings.conf"
  BANANA_BOARD="$model" qemu-aarch64 -cpu cortex-a53 -L "$root" "$bin" --assets "$root/usr/share/banana/rnds" --banana "$root/usr/share/banana/banana" --systems "$root/etc/banana/systems.conf" --roms "$out/roms" --data "$out/data" --headless "$out/" --script owner-dashboard-check --size 1280x960
  python3 -B "$here/compare.py" "$ref-$lang" "$out"
 done
done

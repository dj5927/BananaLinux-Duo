#!/usr/bin/env bash
# Test-only, run against a trusted, read-only extracted Lite root.
set -euo pipefail
[[ $# == 5 ]] || { echo "usage: bash run106.sh LITE_ROOT TEST_UI NEW_OUT REFERENCE_PREFIX SHARED_ROOT" >&2; exit 2; }
here=$(dirname "$(realpath "$0")")
root=$(realpath -e "$1")
ui=$(realpath -e "$2")
base=$(realpath -m "$3")
mkdir "$base"
runs=()
for fn in mode f1; do
  unset TEST_F1
  if [[ $fn == f1 ]]; then export TEST_F1=1; fi
  for pad in hat button stick; do
    unset TEST_BUTTON TEST_STICK
    case "$pad" in
      button) export TEST_BUTTON=1 ;;
      stick) export TEST_STICK=1 ;;
    esac
    for lang in ko en; do
      out="$base/$fn-$pad-$lang"
      mkdir -p "$out/data" "$out/roms"
      printf 'language = %s\n' "$lang" > "$out/data/settings.conf"
      qemu-aarch64 -L "$root" "$ui" --assets "$root/usr/share/banana/rnds" \
        --banana "$root/usr/share/banana/banana" --systems "$root/etc/banana/systems.conf" \
        --roms "$out/roms" --data "$out/data" --headless "$out/" \
        --script owner-dashboard-check --size 1280x960 2>&1 | tee "$out/result.log"
      grep -q 'PASS PS2 pending evdev chords' "$out/result.log"
      grep -q 'PASS SA dashboard 6 engines' "$out/result.log"
      runs+=("$out")
    done
  done
done
python3 -B "$here/../horizontal/readback.py" "$root" "${runs[@]}"
python3 -B "$here/compare106.py" "$base" "$4"
for r in "$root" "$(realpath -e "$5")"; do
  PYTHONHOME="$r/usr" qemu-aarch64 -L "$r" "$r/usr/bin/python3.14" -B \
    "$here/profile106.py" "$r" "${runs[@]}"
done

#!/usr/bin/env bash
set -euo pipefail
dir=$(dirname "$(realpath "$0")")
ui=$(realpath "${1:?path to disposable UI tree}")
src="$ui/src/settings_gamepanel.cpp"
test -f "$src" && test ! -L "$src" || exit 1
echo "e3c0c592dee9f73675f30c0d1221692fe5c2a9762127badcba258a49840b8a18  $src" |sha256sum -c -
out=$(mktemp "$ui/src/.horizontal.XXXXXX")
trap 'rm -f -- "$out"' EXIT
patch --batch --fuzz=0 -d "$ui" -p1 -o "$out" < "$dir/horizontal.patch"
echo "898a3de18551c5dee8778602ce2c145f40c6734f54393476aa11f31de6e4105b  $out" |sha256sum -c -
chmod --reference="$src" "$out"
mv "$out" "$src"

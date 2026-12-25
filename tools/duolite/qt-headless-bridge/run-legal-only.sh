#!/bin/bash
# SPDX-License-Identifier: MIT
# Actual named Weston legal-only, under a separate unprivileged net namespace.
set -Eeuo pipefail
[[ $# == 4 && $(id -u) != 0 && $(readlink /proc/self/ns/net) != "$4" ]] || exit 78
br=$(realpath "$1"); out=$(realpath "$2"); src=$(realpath "$3")
[[ "$out" != "$src" && "$out" != "$br" && -d "$out/dl" && -s "$out/.config" &&
   ! -e "$out/legal-info" && ! -e "$out/weston-legal-info.log" && ! -e "$out/weston-legal.exit" ]] || exit 78
[[ $(python3 -B "$src/tools/duolite/qt-headless-bridge/verify-legal-input.py" "$out/.config" "$src" "$br") == PASS ]] || exit 78
awk '/^MemAvailable:/ {if($2 < 5242880) exit 1}' /proc/meminfo
[[ $(df -PB1 "$out" | awk 'NR==2 {print $4}') -ge 42949672960 ]] || exit 78
rc=0
umask 077
model=$(basename "$out")
goals=(legal-info-prepare weston-all-legal-info)
extra=()
if [[ "$model" == sm7750 ]]; then
    goals=(sm7750-common-weston-headless-legal-info)
    extra=(BR2_CMAKE_CANDIDATES= SM7750_WESTON_HEADLESS_LEGAL_OPT_IN=source-legal-only-v1)
elif [[ "$model" != lite ]]; then exit 78; fi
make -C "$br" O="$out" BR2_EXTERNAL="$src/buildroot" BR2_DL_DIR="$out/dl" \
    BR2_CCACHE_DIR="$out/ccache" BR2_PRIMARY_SITE= BR2_BACKUP_SITE= -j1 \
    "${extra[@]}" "${goals[@]}" > "$out/weston-legal-info.log" 2>&1 || rc=$?
printf '%s\n' "$rc" > "$out/weston-legal.exit"
exit "$rc"


#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Explicit package qualification only. No rootfs, kernel, device or OTA.
set -euo pipefail
[[ $# == 3 ]] || { echo 'usage: qualify-peel-package.sh BUILDROOT NEW_WORK legal|compile' >&2; exit 64; }
repo=$(cd "$(dirname "$0")/../.." && pwd)
br=$(realpath -e "$1");work=$(realpath -m "$2");phase=$3
[[ $phase = legal || $phase = compile ]]; [[ ! -e $work ]]
[[ $(git -C "$br" rev-parse HEAD) = 679b9ead7620bbf193620d1ebf56f53c1764d37a ]]
mkdir -p "$work"/{out,dl,cache,home,tmp}
export HOME="$work/home" TMPDIR="$work/tmp" LC_ALL=C.UTF-8
args=(--no-print-directory -C "$br" O="$work/out" BR2_EXTERNAL="$repo/buildroot"
      BR2_DL_DIR="$work/dl" BR2_CCACHE_DIR="$work/cache" BR2_PRIMARY_SITE= BR2_BACKUP_SITE=
      BR2_DEFCONFIG="$repo/buildroot/configs/banana_duolite_peel_compile_defconfig")
make "${args[@]}" defconfig
grep -qx 'BR2_PACKAGE_BANANA_PEEL_NATIVE=y' "$work/out/.config"
grep -qx 'BR2_BANANA_DUOLITE=y' "$work/out/.config"
if grep -Eq '^BR2_(LINUX_KERNEL|TARGET_ROOTFS_[A-Z0-9_]+|PACKAGE_QCOM_ADRENO_FIRMWARE|PACKAGE_LINUX_FIRMWARE)=y' "$work/out/.config"; then
    echo 'Refusing image/kernel/vendor firmware configuration' >&2; exit 78
fi
make "${args[@]}" show-info >"$work/show-info.json"
python3 -B "$repo/tools/duolite/qualify-peel-package.py" graph "$work/show-info.json"
# Extract via custom positive manifests. Buildroot legal-info records the
# selected notices but REDISTRIBUTE=NO: never upload raw downloaded inputs.
make "${args[@]}" banana-peel-native-extract
make "${args[@]}" legal-info 2>&1 | tee "$work/legal-info.log"
if grep -Eqi 'ERROR:.*legal-info|legal-info.*ERROR' "$work/legal-info.log"; then exit 78; fi
stage="$work/out/build/banana-peel-native-0.3.1-duolite.2"
python3 -B "$repo/tools/duolite/qualify-peel-package.py" notices "$stage"
if [[ $phase = compile ]]; then
    make "${args[@]}" BANANA_PEEL_NATIVE_COMPILE_ONLY=1 banana-peel-native
    readelf=$work/out/host/bin/aarch64-buildroot-linux-gnu-readelf
    [[ -x $readelf ]]
    python3 -B "$repo/tools/duolite/qualify-peel-package.py" compile "$stage" --readelf "$readelf"
fi
echo 'Peel package qualification only; no runtime release.'

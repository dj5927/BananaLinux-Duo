#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Fresh public source/legal witness or separately authorized native compile.
set -euo pipefail
[[ $# == 3 || $# == 4 ]]
phase=$1; repo=$(realpath -e "$2"); work=$(realpath -m "$3")
[[ $phase = legal || $phase = compile ]]
[[ $GITHUB_REPOSITORY = dj5927/BananaLinux-Duo && $GITHUB_REF = refs/heads/main ]]
[[ $(git -C "$repo" rev-parse HEAD) = "$GITHUB_SHA" ]]
[[ ! -e $work && $(id -u) != 0 ]]
if [[ $phase = compile ]]; then
  [[ $# == 4 ]]
  python3 -B "$repo/tools/duolite/verify-peel-prior-legal.py" "$4"
else
  [[ $# == 3 && -z ${LEGAL_RUN_ID:-} ]]
fi
unset GH_TOKEN LEGAL_RUN_ID
mkdir -p "$work"/{out,dl,cache,home,tmp}
br="$work/buildroot"
git -c core.hooksPath=/dev/null clone --depth 1 --branch 2026.02.3 https://github.com/buildroot/buildroot.git "$br"
[[ $(git -C "$br" rev-parse HEAD) = 679b9ead7620bbf193620d1ebf56f53c1764d37a ]]
[[ $(cmake --version | head -1) = 'cmake version 3.28.3' ]]
clean=(PATH=/usr/bin:/bin HOME="$work/home" TMPDIR="$work/tmp" LC_ALL=C.UTF-8)
uid=$(id -u); gid=$(id -g)
offline() {
  sudo -n /usr/bin/unshare --net /usr/bin/setpriv --reuid="$uid" --regid="$gid" --clear-groups --no-new-privs /usr/bin/env -i "${clean[@]}" "$@"
}
[[ "$(offline /usr/bin/readlink /proc/self/ns/net)" != "$(readlink /proc/self/ns/net)" ]]
args=(--no-print-directory -C "$br" O="$work/out" BR2_EXTERNAL="$repo/buildroot"
  BR2_DL_DIR="$work/dl" BR2_CCACHE_DIR="$work/cache" BR2_PRIMARY_SITE= BR2_BACKUP_SITE=
  BR2_DEFCONFIG="$repo/buildroot/configs/banana_duolite_peel_compile_defconfig")
offline make "${args[@]}" defconfig
grep -qx 'BR2_PACKAGE_BANANA_PEEL_NATIVE=y' "$work/out/.config"
grep -qx 'BR2_BANANA_DUOLITE=y' "$work/out/.config"
if grep -Eq '^BR2_(LINUX_KERNEL|TARGET_ROOTFS_[A-Z0-9_]+|PACKAGE_QCOM_ADRENO_FIRMWARE|PACKAGE_LINUX_FIRMWARE)=y' "$work/out/.config"; then exit 78; fi
offline make "${args[@]}" show-info >"$work/show-info.json"
verify="$repo/tools/duolite/qualify-peel-package.py"
witness="$repo/tools/duolite/peel-source-witness.py"
python3 -B "$verify" graph "$work/show-info.json"
python3 -B "$witness" graph "$work/show-info.json" --buildroot "$br"
# Only graph-pinned SHA256/512 source declarations can enter the cold cache.
env -i "${clean[@]}" python3 -B "$witness" fetch "$work/dl"
offline make "${args[@]}" banana-peel-native-extract
offline make "${args[@]}" legal-info-prepare banana-peel-native-all-legal-info 2>&1 | tee "$work/legal-info.log"
if grep -Eqi '^[[:space:]]*ERROR|ERROR:.*legal-info|legal-info.*ERROR' "$work/legal-info.log"; then exit 78; fi
stage="$work/out/build/banana-peel-native-0.3.1-duolite.2"
python3 -B "$verify" notices "$stage"
python3 -B "$repo/tools/duolite/verify-peel-full-legal.py" "$work/show-info.json" "$br" "$work/out/legal-info"
python3 -B "$witness" verify "$work/dl"
[[ ! -e "$stage/.stamp_built" && ! -e "$stage/opengl-build" && ! -e "$stage/vulkan-build" ]]
echo "PEEL_LEGAL_WITNESS head=$GITHUB_SHA graph=58 sources=51 selected_notices=40 all_notices=97 buildroot_notice=1 runtime=disabled"
if [[ $phase = compile ]]; then
  offline make -j2 "${args[@]}" BANANA_PEEL_NATIVE_COMPILE_ONLY=1 banana-peel-native-build
  cross=$(offline make -s "${args[@]}" printvars 'VARS=TARGET_CROSS')
  [[ $cross = TARGET_CROSS="$work"/out/host/bin/aarch64-* && $cross != *$'\n'* ]]
  readelf="${cross#TARGET_CROSS=}readelf"
  [[ -x $readelf ]]
  python3 -B "$verify" compile "$stage" --readelf "$readelf"
fi
[[ ! -e "$work/out/target/usr/lib/banana/peel-duolite" ]]
[[ ! -e "$work/out/images" || -z $(find "$work/out/images" -type f -print -quit) ]]
echo "PEEL_PACKAGE_ONLY phase=$phase head=$GITHUB_SHA no-delivery no-runtime no-OTA"

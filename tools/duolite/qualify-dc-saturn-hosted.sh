#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
[[ $# == 4 ]]
phase=$1; engine=$2; repo=$(realpath -e "$3"); work=$(realpath -m "$4")
[[ "$phase" = legal || "$phase" = compile ]]
case "$engine" in
  flycast2021-offline) pkg=banana-flycast2021-offline; version=603814c9f73b773c455d9a497f389d2f93a257fd; cfg=banana_duolite_flycast2021_offline_defconfig; kconfig=BR2_PACKAGE_BANANA_FLYCAST2021_OFFLINE; flag=BANANA_FLYCAST2021_COMPILE_ONLY=1 ;;
  pirry-native) pkg=banana-pirry-native; version=4b7b7721ad9de6039281390762372f364a1f30a6; cfg=banana_duolite_pirry_native_defconfig; kconfig=BR2_PACKAGE_BANANA_PIRRY_NATIVE; flag=BANANA_PIRRY_COMPILE_ONLY=1 ;;
  *) exit 64 ;;
esac
[[ "$GITHUB_REPOSITORY" = dj5927/BananaLinux-Duo && "$GITHUB_REF" = refs/heads/main ]]
[[ "$(git -C "$repo" rev-parse HEAD)" = "$GITHUB_SHA" ]]
[[ ! -e "$work" && "$(id -u)" != 0 ]]
tree=$(git -C "$repo" rev-parse 'HEAD^{tree}')
export BANANA_SOURCE_TREE="$tree"
mkdir -p "$work"/{out,dl,cache,home,tmp,evidence}
if [[ "$phase" = compile ]]; then
  python3 -B "$repo/tools/duolite/dc-saturn-prior-legal.py" "$engine" "$work/prior-legal.json" "$work/prior-binding.json"
else
  [[ -z ${LEGAL_RUN_ID:-} ]]
fi
unset GH_TOKEN LEGAL_RUN_ID
br="$work/buildroot"
git -c core.hooksPath=/dev/null clone --depth 1 --branch 2026.02.3 https://github.com/buildroot/buildroot.git "$br"
[[ "$(git -C "$br" rev-parse HEAD)" = 679b9ead7620bbf193620d1ebf56f53c1764d37a ]]
[[ "$(cmake --version | head -1)" = 'cmake version 3.28.3' ]]
clean=(PATH=/usr/bin:/bin HOME="$work/home" TMPDIR="$work/tmp" LC_ALL=C.UTF-8)
uid=$(id -u); gid=$(id -g)
offline() {
  sudo -n /usr/bin/unshare --net /usr/bin/setpriv --reuid="$uid" --regid="$gid" --clear-groups --no-new-privs /usr/bin/env -i "${clean[@]}" "$@"
}
[[ "$(offline /usr/bin/readlink /proc/self/ns/net)" != "$(readlink /proc/self/ns/net)" ]]
# The target source/compile stage receives no connector credentials or network.
args=(--no-print-directory -C "$br" O="$work/out" BR2_EXTERNAL="$repo/buildroot"
 BR2_DL_DIR="$work/dl" BR2_CCACHE_DIR="$work/cache" BR2_PRIMARY_SITE= BR2_BACKUP_SITE=
 BR2_DEFCONFIG="$repo/buildroot/configs/$cfg")
offline make "${args[@]}" defconfig
grep -qx "$kconfig=y" "$work/out/.config"
grep -qx 'BR2_BANANA_DUOLITE=y' "$work/out/.config"
if grep -Eq '^BR2_(LINUX_KERNEL|TARGET_ROOTFS_[A-Z0-9_]+|PACKAGE_QCOM_ADRENO_FIRMWARE|PACKAGE_LINUX_FIRMWARE)=y' "$work/out/.config"; then exit 78; fi
# Opposite lane and unrelated standalone compile packages stay off.
for k in BR2_PACKAGE_BANANA_FLYCAST2021_OFFLINE BR2_PACKAGE_BANANA_PIRRY_NATIVE BR2_PACKAGE_BANANA_PEEL_NATIVE BR2_PACKAGE_LIBRETRO_FLYCAST2021 BR2_PACKAGE_DODAKVARTER; do
  [[ "$k" = "$kconfig" ]] || ! grep -qx "$k=y" "$work/out/.config"
done
offline make "${args[@]}" show-info > "$work/show-info.json"
w="$repo/tools/duolite/dc-saturn-witness.py"
python3 -B "$w" "$engine" graph "$work/show-info.json" "$br"
env -i "${clean[@]}" python3 -B "$w" "$engine" fetch "$work/dl"
offline make "${args[@]}" "$pkg-extract"
offline make "${args[@]}" legal-info-prepare "$pkg-all-legal-info" 2>&1 | tee "$work/legal-info.log"
if grep -Eqi '^[[:space:]]*ERROR|ERROR:.*legal-info|legal-info.*ERROR' "$work/legal-info.log"; then exit 78; fi
python3 -B "$w" "$engine" receipt "$work" "$work/show-info.json" "$br" "$work/evidence/legal-receipt.json" --commit "$GITHUB_SHA" --tree "$tree"
if [[ "$phase" = compile ]]; then
  # Independently repeat exact legal witness before any target build.
  cmp "$work/evidence/legal-receipt.json" "$work/prior-legal.json"
  offline make -j2 "${args[@]}" "$flag" "$pkg-build"
  cross=$(offline make -s "${args[@]}" printvars 'VARS=TARGET_CROSS')
  [[ "$cross" = TARGET_CROSS="$work"/out/host/bin/aarch64-* && "$cross" != *$'\n'* ]]
  readelf="${cross#TARGET_CROSS=}readelf"; [[ -x "$readelf" ]]
  python3 -B "$w" "$engine" compile-receipt "$work" "$work/evidence/legal-receipt.json" "$readelf" "$work/evidence/compile-receipt.json"
  cp "$work/prior-binding.json" "$work/evidence/prior-binding.json"
fi
[[ ! -e "$work/out/images" || -z "$(find "$work/out/images" -type f -print -quit)" ]]
[[ ! -e "$work/out/target/usr/lib/libretro/flycast2021_libretro.so" && ! -e "$work/out/target/usr/bin/yabasanshiro" ]]
echo "DC_SATURN_PACKAGE_ONLY engine=$engine phase=$phase head=$GITHUB_SHA no-runtime no-deployment no-OTA"

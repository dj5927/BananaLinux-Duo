#!/bin/sh
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if { [ -n "${BR2_CONFIG:-}" ] && grep -qx 'BR2_BANANA_DUOLITE_OWNER_CLEAN_ROOT=y' "$BR2_CONFIG"; } ||
   [ -e "$TARGET_DIR/etc/banana/owner-root-incomplete" ] || [ -L "$TARGET_DIR/etc/banana/owner-root-incomplete" ] ||
   [ -e "${BASE_DIR:-/nonexistent}/.banana-duolite-owner-clean-build-v1" ]; then
    echo "Owner-clean root is incomplete; factory SD image generation forbidden" >&2
    exit 1
fi
a=$(cat /proc/sys/kernel/random/uuid)
b=$(cat /proc/sys/kernel/random/uuid)
test "$a" != "$b"
sed "s/@DUO_ROOT_A@/$a/g" "$HERE/banana.conf" > "$BINARIES_DIR/banana.conf"
sed -e "s/@DUO_ROOT_A@/$a/g" -e "s/@DUO_ROOT_B@/$b/g" "$HERE/genimage.cfg" > "$BUILD_DIR/duolite-genimage.cfg"
rm -rf "$BUILD_DIR/genimage-duolite.tmp"
genimage --rootpath "$TARGET_DIR" --tmppath "$BUILD_DIR/genimage-duolite.tmp" \
    --inputpath "$BINARIES_DIR" --outputpath "$BINARIES_DIR" --config "$BUILD_DIR/duolite-genimage.cfg"
python3 "$HERE/verify-boot-fat.py" "$BINARIES_DIR/banana-duolite.img"
python3 "$HERE/verify-duolite-ab.py" verify "$BINARIES_DIR/banana-duolite.img" "$BINARIES_DIR/rootfs.squashfs"
gzip -kf6 "$BINARIES_DIR/banana-duolite.img"
( cd "$BINARIES_DIR" && sha256sum banana-duolite.img.gz > banana-duolite.img.gz.sha256 )

#!/bin/sh
# This test does not open real DRM or input devices.
set -eu
cd "$(dirname "$0")/.."
out=$(mktemp -d "${TMPDIR:-/tmp}/banana-display.XXXXXX")
trap 'rm -rf "$out"' EXIT
CXX=${CXX:-c++}
PC=${PKG_CONFIG:-pkg-config}
for test in scanout-test plane-selection-test home-independent-scheduler-test home-frame-pacer-test duo-display-trace-test duo-first-present-trace-test; do
    "$CXX" -std=c++17 -O2 -Isrc "tests/$test.cpp" -o "$out/$test"
    "$out/$test"
done
"$CXX" -std=c++17 -O2 -ffunction-sections -fdata-sections -Wl,--gc-sections -Isrc $($PC --cflags libdrm) \
    tests/home-independent-kms-test.cpp src/kms.cpp src/colors.cpp $($PC --libs libdrm) -o "$out/kms"
"$out/kms"
"$CXX" -std=c++17 -O2 -ffunction-sections -fdata-sections -Wl,--gc-sections -Isrc $($PC --cflags libdrm) \
    tests/duo-game-return-kms-test.cpp src/kms.cpp src/colors.cpp $($PC --libs libdrm) -o "$out/return"
"$out/return"
"$CXX" -std=c++17 -O2 -ffunction-sections -fdata-sections -Wl,--gc-sections -Isrc \
    tests/duolite-panel-geometry-test.cpp src/soft.cpp -lpthread -o "$out/geometry"
"$out/geometry"
# V2 owner is a candidate only: no marker, no physical DRM requests.
board=../buildroot/board/duolite
CC=${CC:-cc}
"$CC" -std=c11 -O2 "$board/test-fbneo-dual-picture.c" -o "$out/fbneo-picture"
"$out/fbneo-picture"
"$CC" -std=c11 -O2 "$board/test-fbneo-dual-transport.c" -o "$out/fbneo-transport"
"$out/fbneo-transport"
"$CXX" -std=c++17 -O2 -DBANANA_DUO_FBNEO_OWNER -Isrc -I"$board" tests/duo-fbneo-owner-test.cpp -o "$out/fbneo-owner"
"$out/fbneo-owner"
# Native NDS is a candidate only; mock exact six-object handoff and geometry.
"$CXX" -std=c++17 -O2 -ffunction-sections -fdata-sections -Wl,--gc-sections -Isrc $($PC --cflags libdrm) \
    tests/duolite-bananads-native-owner-test.cpp src/kms.cpp src/colors.cpp $($PC --libs libdrm) -o "$out/nds-native-owner"
"$out/nds-native-owner"
"$CXX" -std=c++17 -O2 -I"$board/bananads-native" "$board/bananads-native/test-native-geometry.cpp" -o "$out/nds-native-geometry"
"$out/nds-native-geometry"
# EasyRPG exact top-only lease preflight/post-create verification, no real DRM.
"$CXX" -std=c++17 -O2 -ffunction-sections -fdata-sections -Wl,--gc-sections -Isrc $($PC --cflags libdrm) \
    tests/duolite-easyrpg-lease-test.cpp src/kms.cpp src/colors.cpp $($PC --libs libdrm) -o "$out/easyrpg-lease"
"$out/easyrpg-lease"
# GBADS private native lower owner: exact DP-1 event and touch generation.
"$CXX" -std=c++17 -O2 -DBANANA_DUO_GBADS_OWNER -ffunction-sections -fdata-sections -Wl,--gc-sections -Isrc -I"$board" $($PC --cflags libdrm) \
    tests/duolite-gbads-parent-owner-test.cpp src/kms.cpp src/colors.cpp $($PC --libs libdrm) -o "$out/gbads-owner"
"$out/gbads-owner"

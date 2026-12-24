#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Local isolated package build only. No Actions, installer, rootfs or upload.
set -euo pipefail
[[ "${DUO_QT6121_LOCAL_PACKAGE_QA:-}" == 1 && $# == 5 && $(uname -m) == x86_64 ]] || exit 78
[[ -n "${DUO_QT6121_LOCAL_ROOT:-}" && "$DUO_QT6121_LOCAL_ROOT" = /* && "$DUO_QT6121_LOCAL_ROOT" != / ]] || exit 78
tmp=$(realpath "$DUO_QT6121_LOCAL_ROOT")
repo=$(realpath "$1")
br=$(realpath "$2")
w=$(realpath -m "$3")
logs=$(realpath -m "$4")
cache=$(realpath -m "$5")
here=$(cd -- "$(dirname "$0")" && pwd -P)
for p in "$w" "$logs" "$cache"; do
  [[ "$p" == "$tmp/"* && "$p" != "$repo/"* && "$p" != "$br/"* ]] || exit 78
done
[[ "$w" != "$logs" && "$w" != "$cache" && "$logs" != "$cache" &&
   "$w" != "$logs/"* && "$logs" != "$w/"* && "$w" != "$cache/"* && "$cache" != "$w/"* &&
   "$logs" != "$cache/"* && "$cache" != "$logs/"* && ! -e "$w" && ! -e "$logs" ]] || exit 78
mkdir -- "$logs"
mkdir -p "$cache"/{dl,ccache}
for p in "$cache" "$cache/dl" "$cache/ccache"; do [[ ! -L "$p" && -d "$p" ]] || exit 78; done
exec > >(tee -a "$logs/entrypoint.log") 2>&1
printf '%s\n' "source_commit=$(git -C "$repo" rev-parse HEAD)" "buildroot_commit=$(git -C "$br" rev-parse HEAD)"
free=$(df -Pk "$tmp" | awk 'END {print $4}')
[[ "$free" =~ ^[0-9]+$ && "$free" -ge 41943040 ]] || { echo 'BLOCKED: <40 GiB free'; exit 78; }
jobs=${DUO_QT6121_JOBS:-2}
[[ "$jobs" =~ ^[1-4]$ ]] || exit 78
for tool in git make python3 timeout readelf qemu-aarch64 aarch64-linux-gnu-gcc; do command -v "$tool" >/dev/null; done
qemu=$(command -v qemu-aarch64)
file "$qemu" > "$logs/qemu-file.txt"
"$qemu" --version | sed -n '1p' > "$logs/qemu-version.txt"
testdir=$(mktemp -d "$logs/.qt6121-probe.XXXXXX")
trap 'rm -f -- "$testdir/qt-socket"; rmdir -- "$testdir"' EXIT
aarch64-linux-gnu-gcc -std=c11 -Wall -Wextra -Werror -static \
    "$here/socket-preflight.c" -o "$testdir/qt-socket"
timeout -k 3 10 "$qemu" -cpu cortex-a72 -L / "$testdir/qt-socket" 2>&1 | tee "$logs/socket-preflight.log"
grep -Fx 'QEMU_AARCH64_AF_UNIX_MEMFD_SCM_RIGHTS_OK' "$logs/socket-preflight.log"

export GIT_HTTP_LOW_SPEED_LIMIT=512 GIT_HTTP_LOW_SPEED_TIME=90
timeout -k 15 10m python3 -B "$here/prepare.py" "$repo" "$br" "$w" 2>&1 | tee "$logs/recipe.log"
cp -- "$w/RECIPE.txt" "$w/DEPENDENCIES.txt" "$w/out/.config" "$logs/"
o="$w/out"
build=(make -C "$w/br" O="$o" BR2_EXTERNAL="$repo/buildroot" BR2_DL_DIR="$cache/dl" BR2_CCACHE_DIR="$cache/ccache")
toolplan="$logs/build-tools.txt"
"${build[@]}" -s --no-print-directory printvars     'VARS=BR2_CMAKE BR2_CMAKE_HOST_DEPENDENCY TARGET_CXX HOST_DIR STAGING_DIR' > "$toolplan"
mode=$(python3 -B "$here/check-sdk.py" "$o" "$logs" --tool-plan "$toolplan" --plan)
bootstrap=(toolchain)
case "$mode" in host-cmake) bootstrap+=(host-cmake) ;; runner-cmake) ;; *) exit 78 ;; esac
# Materialize only the pinned toolchain (and host CMake only when selected),
# then check the real wrapper and compile/run a trivial cross-CMake executable.
timeout -k 20 25m "${build[@]}" -j "$jobs" "${bootstrap[@]}" 2>&1 | tee "$logs/toolchain.log"
cmake=$(python3 -B "$here/check-sdk.py" "$o" "$logs" --tool-plan "$toolplan" --ready-cmake)
sysroot=$(python3 -B "$here/check-sdk.py" "$o" "$logs" --print-sysroot)
"$cmake" --version > "$logs/cmake-version.txt"
mkdir "$w/tool-contract-src"
cat > "$w/tool-contract-src/CMakeLists.txt" <<'CMAKE'
cmake_minimum_required(VERSION 3.25)
project(DuoQtToolContract LANGUAGES CXX)
add_executable(duo-qt-tool-contract main.cpp)
CMAKE
cat > "$w/tool-contract-src/main.cpp" <<'CPP'
#include <cstdlib>
#include <cstring>
#include <cstdio>
int main(int argc, char **argv) {
    const char *const token = std::getenv("DUO_QT_QEMU_TEST");
    if (argc != 2 || !token || std::strcmp(token, "arm64") ||
        std::strcmp(argv[1], "client-argv-ok")) return 7;
    std::puts("DUO_QT6121_CMAKE_CROSS_QEMU_CONTRACT_OK");
}
CPP
clean=(env -i PATH="/usr/local/bin:/usr/bin:/bin" HOME="$logs" LC_ALL=C)
timeout -k 5 45 "${clean[@]}" "$cmake" -S "$w/tool-contract-src" -B "$w/tool-contract"   -DCMAKE_TOOLCHAIN_FILE="$o/host/share/buildroot/toolchainfile.cmake"   -DCMAKE_SKIP_RPATH=ON 2>&1 | tee "$logs/tool-contract-configure.log"
timeout -k 5 30 "${clean[@]}" "$cmake" --build "$w/tool-contract" -j "$jobs"   2>&1 | tee "$logs/tool-contract-build.log"
readelf -h "$w/tool-contract/duo-qt-tool-contract" | grep -F AArch64
timeout -k 3 12 "$qemu" -cpu cortex-a72 -L "$sysroot" -E DUO_QT_QEMU_TEST=arm64   "$w/tool-contract/duo-qt-tool-contract" client-argv-ok 2>&1 | tee "$logs/tool-contract-run.log"
grep -Fx 'DUO_QT6121_CMAKE_CROSS_QEMU_CONTRACT_OK' "$logs/tool-contract-run.log"

# The cache contains only the four exact public, checksum-verified Qt archives.
source_cache="$cache/qt-public"
python3 -B "$here/qt-source-cache.py" restore "$source_cache" "$cache/dl"
timeout -k 15 12m "${build[@]}" qt6base-source qt6multimedia-source qt6shadertools-source     host-qt6tools-source 2>&1 | tee "$logs/source.log"
python3 -B "$here/qt-source-cache.py" stage "$source_cache" "$cache/dl" | tee "$logs/source-cache.log"
python3 -B "$here/verify-qt-sources.py" "$w/br" "$cache/dl" "$logs/qt-source-licenses.json"

# Named builds do not install Kconfig-only runtime dependencies for Weston.
# Materialize the pinned XKB database in the intended target before the long Qt build.
grep -Fx BR2_PACKAGE_XKEYBOARD_CONFIG=y "$o/.config"
timeout -k 20 25m "${build[@]}" -j "$jobs" xkeyboard-config 2>&1 | tee "$logs/xkb-package.log"
python3 -B "$here/check-xkb-target.py" "$o/target" | tee "$logs/xkb-target.log"

# QtWaylandClient and its scanner are built by qt6base (Qt >=6.11); do not
# build or count the legacy qt6wayland repository as a QPA test.
timeout -k 90 215m "${build[@]}" -j "$jobs" \
    qt6base qt6multimedia qt6shadertools host-qt6tools weston 2>&1 | tee "$logs/packages.log"
python3 -B "$here/check-sdk.py" "$o" "$logs" --tool-plan "$toolplan" 2>&1 | tee "$logs/sdk.log"
timeout -k 10 5m "${clean[@]}" "$cmake" -S "$here/smoke" -B "$w/widget" \
    -DCMAKE_TOOLCHAIN_FILE="$o/host/share/buildroot/toolchainfile.cmake" \
    -DQT_HOST_PATH="$o/host" -DQt6_DIR="$sysroot/usr/lib/cmake/Qt6" -DCMAKE_FIND_ROOT_PATH_MODE_PACKAGE=ONLY \
    -DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF -DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF \
    -DCMAKE_SKIP_RPATH=ON 2>&1 | tee "$logs/client-configure.log"
timeout -k 20 10m "${clean[@]}" "$cmake" --build "$w/widget" -j "$jobs" 2>&1 | tee "$logs/client-build.log"
readelf -hdV "$w/widget/duo-qt6-wayland-smoke" > "$logs/client-elf.txt"
grep -Fq 'AArch64' "$logs/client-elf.txt"
# Reproduce exact bfa legacy Qt CMake API and host/target split, without
# building or installing DuckStation and without a display or network request.
timeout -k 10 5m "${clean[@]}" "$cmake" -S "$here/legacy-frontend-smoke" -B "$w/legacy-contract" \
    -DCMAKE_TOOLCHAIN_FILE="$o/host/share/buildroot/toolchainfile.cmake" \
    -DQT_HOST_PATH="$o/host" -DQt6_DIR="$sysroot/usr/lib/cmake/Qt6" \
    -DQt6LinguistTools_DIR="$o/host/lib/cmake/Qt6LinguistTools" \
    -DCMAKE_FIND_ROOT_PATH_MODE_PACKAGE=ONLY -DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF \
    -DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF -DCMAKE_SKIP_RPATH=ON 2>&1 | tee "$logs/legacy-configure.log"
timeout -k 20 10m "${clean[@]}" "$cmake" --build "$w/legacy-contract" -j "$jobs" 2>&1 | tee "$logs/legacy-build.log"
release=$(realpath "$(cat "$w/legacy-contract/host-lrelease.txt")")
[[ "$release" = "$o/host/"* && -x "$release" && "$(basename "$release")" == lrelease ]]
readelf -h "$release" > "$logs/legacy-lrelease-elf.txt"
grep -Fq 'Advanced Micro Devices X86-64' "$logs/legacy-lrelease-elf.txt"
"$release" -version > "$logs/legacy-lrelease-version.txt" 2>&1
grep -E '(^|[^0-9.])6[.]12[.]1([^0-9.]|$)' "$logs/legacy-lrelease-version.txt"
legacy="$w/legacy-contract/duo-qt6-legacy-smoke"
qm="$w/legacy-contract/translations/legacy-front_ko.qm"
[[ -s "$qm" && ! -L "$qm" && -x "$legacy" ]]
readelf -hdV "$legacy" > "$logs/legacy-client-elf.txt"
grep -Fq 'AArch64' "$logs/legacy-client-elf.txt"
for module in Core Gui Widgets Network; do grep -Fq "[libQt6${module}.so.6]" "$logs/legacy-client-elf.txt"; done
timeout -k 3 20 "${clean[@]}" "$qemu" -cpu cortex-a72 -L "$sysroot" "$legacy" "$qm" 2>&1 | tee "$logs/legacy-run.log"
grep -Fx 'QT6121_LEGACY_FRONTEND_CONTRACT_OK qt=6.12.1 qpa=compile_link network=local_object qm=ko physical=no' "$logs/legacy-run.log"
# No rootfs/firmware, no physical or headless compositor activation here.
printf '%s\n' 'QT6121_LOCAL_PACKAGE_OK sdk=arm64 host-tools=matched headless_runtime=not_run drm=no'


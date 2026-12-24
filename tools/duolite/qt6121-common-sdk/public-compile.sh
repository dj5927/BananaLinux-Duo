#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Called ONLY after actual legal witness, as an unprivileged process in a
# separate network namespace. No package source fetch, device install,
# firmware/rootfs image, binary upload or game runtime.
set -Eeuo pipefail
[[ $# == 5 && $(id -u) != 0 && $(id -u) == "$5" && $(readlink /proc/self/ns/net) != "$4" ]] || exit 78
repo=$(realpath "$1")
commit="$2";work=$(realpath "$3");w="$work/qa";o="$w/out"
here=$(cd -- "$(dirname "$0")" && pwd -P)
[[ "$here" == "$repo/tools/duolite/qt6121-common-sdk" && -d "$o" && -d "$work/dl" ]] || exit 78
free=$(df -Pk "$work" | awk 'END{print $4}')
[[ "$free" =~ ^[0-9]+$ && "$free" -ge 41943040 ]] || exit 78
python3 -B "$here/public-witness.py" compile-admit "$repo" "$commit" "$work"
logs="$work/compile-logs"; [[ ! -e "$logs" ]]; mkdir -m 700 "$logs"
stage=preflight
on_exit() {
    rc=$?
    if (( rc != 0 )); then
        python3 -B - "$work" "$commit" "$stage" "$rc" <<'PYFAIL'
import json,pathlib,sys
w=pathlib.Path(sys.argv[1])
(w/'receipt/compile-failure.json').write_text(json.dumps({'commit':sys.argv[2],'stage':sys.argv[3],'exit_code':int(sys.argv[4]),'distribution_approved':False})+'\n')
PYFAIL
    fi
}
trap on_exit EXIT
jobs=2
build=(make -C "$w/br" O="$o" BR2_EXTERNAL="$repo/buildroot" BR2_DL_DIR="$work/dl" BR2_CCACHE_DIR="$work/cache" BR2_PRIMARY_SITE= BR2_BACKUP_SITE=)
qemu=$(command -v qemu-aarch64 || command -v qemu-aarch64-static)
for tool in git make python3 timeout readelf aarch64-linux-gnu-gcc; do command -v "$tool" >/dev/null; done
python3 -B "$here/test-sdk-path.py"
python3 -B "$here/test-xkb-target.py"
aarch64-linux-gnu-gcc -std=c11 -Wall -Wextra -Werror -static "$here/socket-preflight.c" -o "$logs/qt-socket"
timeout -k 3 10 "$qemu" -cpu cortex-a72 -L / "$logs/qt-socket" | tee "$logs/socket-preflight.log"
grep -Fx QEMU_AARCH64_AF_UNIX_MEMFD_SCM_RIGHTS_OK "$logs/socket-preflight.log"
toolplan="$logs/build-tools.txt"
"${build[@]}" -s --no-print-directory printvars     'VARS=BR2_CMAKE BR2_CMAKE_HOST_DEPENDENCY TARGET_CXX HOST_DIR STAGING_DIR' > "$toolplan"
mode=$(python3 -B "$here/check-sdk.py" "$o" "$logs" --tool-plan "$toolplan" --plan)
bootstrap=(toolchain)
case "$mode" in host-cmake) bootstrap+=(host-cmake) ;; runner-cmake) ;; *) exit 78 ;; esac
stage=toolchain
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
clean=(env -i PATH="/usr/bin:/bin" HOME="$logs" LC_ALL=C)
timeout -k 5 45 "${clean[@]}" "$cmake" -S "$w/tool-contract-src" -B "$w/tool-contract"   -DCMAKE_TOOLCHAIN_FILE="$o/host/share/buildroot/toolchainfile.cmake"   -DCMAKE_SKIP_RPATH=ON 2>&1 | tee "$logs/tool-contract-configure.log"
timeout -k 5 30 "${clean[@]}" "$cmake" --build "$w/tool-contract" -j "$jobs"   2>&1 | tee "$logs/tool-contract-build.log"
readelf -h "$w/tool-contract/duo-qt-tool-contract" | grep -F AArch64
timeout -k 3 12 "$qemu" -cpu cortex-a72 -L "$sysroot" -E DUO_QT_QEMU_TEST=arm64   "$w/tool-contract/duo-qt-tool-contract" client-argv-ok 2>&1 | tee "$logs/tool-contract-run.log"
grep -Fx 'DUO_QT6121_CMAKE_CROSS_QEMU_CONTRACT_OK' "$logs/tool-contract-run.log"

stage=xkb
# Named builds do not install Kconfig-only runtime dependencies for Weston.
# Materialize the pinned XKB database in the intended target before the long Qt build.
grep -Fx BR2_PACKAGE_XKEYBOARD_CONFIG=y "$o/.config"
timeout -k 20 25m "${build[@]}" -j "$jobs" xkeyboard-config 2>&1 | tee "$logs/xkb-package.log"
python3 -B "$here/check-xkb-target.py" "$o/target" | tee "$logs/xkb-target.log"

stage=qt-sdk
# QtWaylandClient and its scanner are built by qt6base (Qt >=6.11); do not
# build or count the legacy qt6wayland repository as a QPA test.
timeout -k 90 250m "${build[@]}" -j "$jobs" \
    qt6base qt6multimedia qt6shadertools host-qt6tools weston 2>&1 | tee "$logs/packages.log"
python3 -B "$here/check-sdk.py" "$o" "$logs" --tool-plan "$toolplan" 2>&1 | tee "$logs/sdk.log"
stage=wayland-client
timeout -k 10 5m "${clean[@]}" "$cmake" -S "$here/smoke" -B "$w/widget" \
    -DCMAKE_TOOLCHAIN_FILE="$o/host/share/buildroot/toolchainfile.cmake" \
    -DQT_HOST_PATH="$o/host" -DQt6_DIR="$sysroot/usr/lib/cmake/Qt6" -DCMAKE_FIND_ROOT_PATH_MODE_PACKAGE=ONLY \
    -DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF -DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF \
    -DCMAKE_SKIP_RPATH=ON 2>&1 | tee "$logs/client-configure.log"
timeout -k 20 10m "${clean[@]}" "$cmake" --build "$w/widget" -j "$jobs" 2>&1 | tee "$logs/client-build.log"
readelf -hdV "$w/widget/duo-qt6-wayland-smoke" > "$logs/client-elf.txt"
grep -Fq 'AArch64' "$logs/client-elf.txt"
# Preserve common SDK compile evidence independently of later legacy ABI checks.
python3 -B - "$work" "$commit" "$sysroot" "$here" <<'PYSDK'
import hashlib,json,pathlib,runpy,sys
w=pathlib.Path(sys.argv[1]);qa=w/'qa';stage=pathlib.Path(sys.argv[3]);sdk=runpy.run_path(str(pathlib.Path(sys.argv[4])/'check-sdk.py'))
files={'wayland_client':qa/'widget/duo-qt6-wayland-smoke'}
for m in ('Core','Gui','Widgets','Network','WaylandClient','Concurrent','DBus','Multimedia','ShaderTools'):
    files['Qt6'+m]=stage/'usr/lib'/('libQt6'+m+'.so.6')
for prefix,label in ((stage,'staging'),(qa/'out/target','target')):
    files['wayland_qpa_'+label]=sdk['path_in'](prefix,[f'{d}/{n}' for d in ('usr/lib/qt6/plugins/platforms','usr/plugins/platforms') for n in ('libqwayland-generic.so','libqwayland.so')])
for name in ('moc','rcc','uic','lrelease','qsb','qtwaylandscanner'):
    files['host_'+name]=sdk['path_in'](qa/'out/host',[f'{d}/{name}' for d in sdk['LIBEXEC']])
hashes={}
for name,p in files.items():
    with p.open('rb') as f: hashes[name]={'sha256':hashlib.file_digest(f,'sha256').hexdigest(),'bytes':p.stat().st_size}
receipt={'scope':'isolated SDK compile/link result only','commit':sys.argv[2],'sdk':'6.12.1','target':'aarch64','wayland_client_linked':True,'legacy_abi_not_yet_tested':True,'physical':False,'weston_runtime':False,'distribution_approved':False,'files':hashes}
(w/'receipt/sdk-result.json').write_text(json.dumps(receipt,sort_keys=True)+'\n')
PYSDK
echo QT_PUBLIC_SDK_WAYLAND_CLIENT_LINK_OK
stage=legacy-abi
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
stage=complete
python3 -B - "$work" "$commit" <<'PYRESULT'
import hashlib,json,pathlib,sys
w=pathlib.Path(sys.argv[1]);qa=w/'qa'
files={'legacy_fixture':qa/'legacy-contract/duo-qt6-legacy-smoke','ko_qm':qa/'legacy-contract/translations/legacy-front_ko.qm'}
hashes={}
for name,p in files.items():
    with p.open('rb') as f: hashes[name]={'sha256':hashlib.file_digest(f,'sha256').hexdigest(),'bytes':p.stat().st_size}
r=json.loads((w/'receipt/sdk-result.json').read_text());r.update({'legacy_abi_not_yet_tested':False,'legacy_abi_linked':True,'synthetic_ko_qm_loaded_qemu':True})
r['files'].update(hashes)
(w/'receipt/compile-result.json').write_text(json.dumps(r,sort_keys=True)+'\n')
PYRESULT
printf '%s\n' 'QT6121_PUBLIC_SDK_COMPILE_LINK_OK sdk=arm64 host-tools=matched headless_runtime=not_run drm=no'

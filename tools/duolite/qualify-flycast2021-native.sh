#!/usr/bin/env bash
# Source-only private package qualification, Ubuntu ARM64 not final target sysroot.
set -euo pipefail
export LC_ALL=C
repo=$(cd "$(dirname "$0")/../.." && pwd)
board="$repo/buildroot/board/duolite/rocknix-dc-saturn"
pkg="$repo/buildroot/package/libretro-flycast2021"
work=$(realpath -m "${2:?fresh work path}")
mode=${1:?fetch or build}
test "$(uname -m)" = aarch64
test "$(dpkg --print-architecture)" = arm64
test "$work" != /
src="$work/source"; ev="$work/evidence"
pin=603814c9f73b773c455d9a497f389d2f93a257fd
case "$mode" in
fetch)
  test ! -e "$work"; mkdir -m 700 -p "$ev" "$src"
  curl --proto '=https' -fsSL --retry 3 "https://codeload.github.com/metallic77/flycast/tar.gz/$pin" -o "$work/source.tar.gz"
  printf '%s  %s\n' 8aa94bdd669bab05a10ff03c8a977eccd41a30063271da3f81a7a50b1a72f4ca "$work/source.tar.gz" | sha256sum -c
  tar -xzf "$work/source.tar.gz" --strip-components=1 -C "$src"
  for patch in "$pkg/"[0-9][0-9]-*.patch; do patch -d "$src" -p1 --fuzz=0 --batch --forward < "$patch"; done
  sed -i -e '/^LDFLAGS[[:space:]]*:=[[:space:]]*$/d' -e '/^CFLAGS[[:space:]]*:=[[:space:]]*$/d' -e '/^CXXFLAGS[[:space:]]*:=[[:space:]]*$/d' "$src/Makefile"
  sed -i 's/define CORE_OPTION_NAME "reicast"/define CORE_OPTION_NAME "flycast2021"/' "$src/core/libretro/libretro_core_option_defines.h"
  install -m0644 "$board/banana-blank-vmu.h" "$src/core/hw/maple/banana-blank-vmu.h"
  python3 -B "$board/prepare-flycast2021-blank-vmu.py" "$src"
  python3 -B "$board/prepare-flycast2021-neep.py" "$src" | tee "$ev/font-generation.txt"
  grep -q '21524e7926c3c30b103d08d8caf2ad93140dbf949b1e55ab60652e2db6ee7134' "$ev/font-generation.txt"
  python3 -B "$board/prepare-flycast2021-dreamcast-only.py" "$src" | tee "$ev/dreamcast-only.txt"
  # Refuse prebuilt objects in actual compile tree and discard archive
  # containing old VMU payload; never redistribute that archive.
  test -z "$(find "$src" -type f \( -name '*.o' -o -name '*.a' -o -name '*.so' -o -name '*.dll' \) -print -quit)"
  rm -- "$work/source.tar.gz"
  sha256sum "$pkg/"[0-9][0-9]-*.patch "$board/"prepare-flycast2021-{blank-vmu,neep,dreamcast-only}.py "$board/banana-blank-vmu.h" > "$ev/patches.sha256"
  find "$src" -type f \( -iname '*license*' -o -iname '*copying*' -o -name 'README.jmk' \) -print0 | sort -z | xargs -0 -r sha256sum > "$ev/license-files.sha256"
  ;;
build)
  python3 -B "$repo/tools/duolite/check-offline-netns.py" "${BANANA_RUNNER_NETNS:?runner netns witness required}" | tee "$ev/offline-network.txt"
  test -f "$ev/patches.sha256"; test ! -e "$src/flycast_libretro.so"
  dpkg-query -W > "$ev/arm64-package-versions.txt"
  cc --version > "$ev/compiler.txt"
  export CFLAGS="-O2 -fstack-protector-strong -MMD -MP -I$src/core/deps/zlib"
  export CXXFLAGS="$CFLAGS"
  make -C "$src" -j2 platform=arm64 ARCH=aarch64 FORCE_GLES=1 HAVE_VULKAN=0 HAVE_OPENMP=0 HAVE_TEXUPSCALE=0 HAVE_LTCG=0 CC=gcc CXX=g++ CC_AS=gcc AR=ar GIT_VERSION=603814c 2>&1 | tee "$ev/build.log"
  python3 -B "$repo/tools/duolite/flycast-used-source.py" "$src" "$ev"
  elf="$src/flycast_libretro.so"
  readelf -h "$elf" > "$ev/elf-header.txt"; grep -q 'Machine:.*AArch64' "$ev/elf-header.txt"
  readelf -d "$elf" > "$ev/elf-dynamic.txt"; grep -q 'NEEDED.*libGLESv2.so.2' "$ev/elf-dynamic.txt"
  ! grep -Ei 'NEEDED.*(mali|vulkan)|RPATH|RUNPATH' "$ev/elf-dynamic.txt"
  readelf --version-info "$elf" > "$ev/elf-symbol-versions.txt"
  ldd "$elf" > "$ev/arm64-loader.txt"; ! grep -q 'not found' "$ev/arm64-loader.txt"
  sha256sum "$elf" > "$ev/elf.sha256"
  gcc -O2 -Wall -I"$src/core/libretro-common/include" "$board/test-flycast2021-abi.c" -ldl -o "$work/abi"
  g++ -O2 -Wall -I"$board" "$board/test-flycast2021-blank-vmu.cpp" -o "$work/vmu"
  mkdir -m700 "$work/bios" "$work/saves" "$work/home"
  env -i PATH=/usr/bin:/bin HOME="$work/home" LC_ALL=C timeout 30 qemu-aarch64 -cpu cortex-a72 "$work/abi" "$elf" "$work/bios" "$work/saves" 2>&1 | tee "$ev/qemu-abi.log"
  grep -q 'GLES2 context request refused safely before emulation' "$ev/qemu-abi.log"
  grep -q "PASS Dreamcast-only" "$ev/qemu-abi.log"
  env -i PATH=/usr/bin:/bin HOME="$work/home" LC_ALL=C timeout 30 qemu-aarch64 -cpu cortex-a72 "$work/vmu" | tee "$ev/qemu-vmu.log"
  grep -q 'PASS blank VMU' "$ev/qemu-vmu.log"
  test -z "$(find "$work/bios" -mindepth 1 -print -quit)"
  printf '%s\n' 'Native ARM64 link/ROM-free ABI+VMU evidence only; license, exact target ABI and physical owner unqualified.' > "$ev/qualification.txt"
  ;;
*) exit 2;;
esac

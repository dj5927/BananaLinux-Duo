#!/usr/bin/env bash
# Private native AArch64 source/link qualification; not a target firmware build.
set -euo pipefail
export LC_ALL=C
repo=$(cd "$(dirname "$0")/../.." && pwd)
board="$repo/buildroot/board/duolite/rocknix-dc-saturn"
work=$(realpath -m "${2:?fresh absolute work directory required}")
mode=${1:?fetch or build}
test "$(uname -m)" = aarch64
test "$(dpkg --print-architecture)" = arm64
test "$work" != /
src="$work/pirry"; deps="$work/deps"; evidence="$work/evidence"
pin=4b7b7721ad9de6039281390762372f364a1f30a6

fetch() {
  local url=$1 commit=$2 dest=$3
  test ! -e "$dest"
  git init -q "$dest"
  git -C "$dest" remote add origin "$url"
  git -C "$dest" -c protocol.file.allow=never fetch --no-tags --depth=1 origin "$commit"
  git -C "$dest" checkout --detach -q FETCH_HEAD
  test "$(git -C "$dest" rev-parse HEAD)" = "$commit"
  printf '%s %s\n' "$url" "$commit" >> "$evidence/source-pins.txt"
}

case "$mode" in
fetch)
  test ! -e "$work"; mkdir -m 700 -p "$deps" "$evidence"
  fetch https://github.com/pirrypirrypirry/yabasanshiro-pirry.git "$pin" "$src"
  eigen="$src/yabause/src/retro_arena/nanogui-sdl/ext/eigen"
  test "$(git -C "$src" ls-tree HEAD "yabause/src/retro_arena/nanogui-sdl/ext/eigen" | awk '{print $3}')" = c34a9130bc585b288703bd9716d7efae194974e2
  rmdir "$eigen" 2>/dev/null || test ! -e "$eigen"
  fetch https://github.com/libigl/eigen.git c34a9130bc585b288703bd9716d7efae194974e2 "$eigen"
  fetch https://github.com/nlohmann/json.git 359f98d14065bf4e53eeb274f5987fd08f16e5bf "$deps/json"
  fetch https://github.com/devmiyax/libchdr.git 074ff1614f2a685f2b5a95b0e788bff6297d5680 "$deps/libchdr"
  fetch https://github.com/madler/zlib.git 50893291621658f355bc5b4d450a8d06a563053d "$deps/zlib"
  # No unreviewed dependency fetches or vendored platform binary link inputs.
  for dep in "$deps/"* "$eigen"; do
    test -z "$(git -C "$dep" ls-tree -r HEAD | awk '$1=="160000"')"
  done
  git -C "$src" apply --check "$repo/tools/saturn-pirry/banana-port.patch"
  git -C "$src" apply "$repo/tools/saturn-pirry/banana-port.patch"
  git -C "$src" apply --check "$board/pirry-lite-rgds-semantics.patch"
  git -C "$src" apply "$board/pirry-lite-rgds-semantics.patch"
  python3 -B "$repo/tools/duolite/prepare-pirry-ci.py" "$src" "$deps"
  # Remove irrelevant prebuilt platform binaries from the worktree, not
  # source provenance; none are permitted as CMake link inputs.
  find "$src" "$deps" -path '*/.git' -prune -o -type f \( -iname '*.dll' -o -iname '*.lib' -o -iname '*.a' -o -iname '*.so' -o -iname '*.dylib' -o -iname '*.exe' -o -iname '*.jar' -o -iname '*.apk' \) -print -exec rm -- {} + > "$evidence/excluded-platform-files.txt"
  sha256sum "$repo/tools/saturn-pirry/banana-port.patch" "$board/pirry-lite-rgds-semantics.patch" "$repo/tools/duolite/prepare-pirry-ci.py" > "$evidence/patches.sha256"
  git -C "$src" diff --stat > "$evidence/source-delta.txt"
  find "$src" "$deps" -path '*/.git' -prune -o -type f \( -iname '*license*' -o -iname '*copying*' -o -iname '*.ttf' \) -print0 | sort -z | xargs -0 -r sha256sum > "$evidence/license-and-font-inventory.sha256"
  ;;
build)
  test -f "$evidence/source-pins.txt"; test ! -e "$work/build"
  # CI invokes this entire phase inside a fresh network namespace.
  python3 -B "$repo/tools/duolite/check-offline-netns.py" "${BANANA_RUNNER_NETNS:?runner netns witness required}" | tee "$evidence/offline-network.txt"
  dpkg-query -W > "$evidence/arm64-package-versions.txt"
  cc --version > "$evidence/compiler.txt"; cmake --version >> "$evidence/compiler.txt"
  cmake -S "$src/yabause" -B "$work/build" -DCMAKE_BUILD_TYPE=Release -DCMAKE_SKIP_RPATH=ON \
    -DYAB_PORTS=retro_arena -DYAB_WANT_DYNAREC_DEVMIYAX=ON -DYAB_WANT_VULKAN=OFF \
    -DYAB_WANT_C68K=OFF -DYAB_WANT_MUSASHI=ON -DYAB_USE_SCSP2=OFF \
    -DUSE_EGL=ON -DUSE_OPENGL=OFF -DCMAKE_VERBOSE_MAKEFILE=ON \
    '-DCMAKE_C_FLAGS=-O3 -mcpu=cortex-a73 -fno-strict-aliasing -D_GNU_SOURCE -Wno-implicit-function-declaration -Wno-incompatible-pointer-types -Wno-int-conversion' \
    '-DCMAKE_CXX_FLAGS=-O3 -mcpu=cortex-a73 -fno-strict-aliasing -D_GNU_SOURCE' \
    '-DCMAKE_EXE_LINKER_FLAGS=-Wl,--allow-multiple-definition' 2>&1 | tee "$evidence/configure.log"
  cmake --build "$work/build" --target yabause-retro-arena -j2 2>&1 | tee "$evidence/build.log"
  elf="$work/build/src/retro_arena/yabasanshiro"
  test -x "$elf"; readelf -h "$elf" > "$evidence/elf-header.txt"
  grep -q 'Machine:.*AArch64' "$evidence/elf-header.txt"
  readelf -d "$elf" > "$evidence/elf-dynamic.txt"
  grep -Eq 'NEEDED.*libSDL2-2.0.so.0' "$evidence/elf-dynamic.txt"
  grep -Eq 'NEEDED.*libGLESv2.so.2' "$evidence/elf-dynamic.txt"
  ! grep -Ei 'NEEDED.*(mali|vulkan)' "$evidence/elf-dynamic.txt"
  if grep -E '\(RPATH\)|\(RUNPATH\)' "$evidence/elf-dynamic.txt"; then
    echo "Pirry executable contains forbidden RPATH/RUNPATH" >&2; exit 2
  fi
  readelf --version-info "$elf" > "$evidence/elf-symbol-versions.txt"
  ldd "$elf" > "$evidence/arm64-loader.txt"
  ! grep -q 'not found' "$evidence/arm64-loader.txt"
  sha256sum "$elf" > "$evidence/elf.sha256"
  test -e "$work/build/src/CMakeFiles/yabause.dir/sh2_dynarec_devmiyax/dynalib_arm64.s.o" || find "$work/build" -name 'dynalib_arm64.s.o' -print -quit | grep -q .
  mkdir -m 700 "$work/no-rom-home"
  smoke=(env -i PATH=/usr/bin:/bin HOME="$work/no-rom-home" LC_ALL=C SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy timeout 15 qemu-aarch64 -cpu cortex-a72 "$elf")
  "${smoke[@]}" --help > "$evidence/qemu-help.txt" 2>&1
  grep -q 'Yaba Sanshiro Pirry 1.6.4' "$evidence/qemu-help.txt"
  "${smoke[@]}" --version > "$evidence/qemu-version.txt" 2>&1
  grep -q 'YabaSanshiro version 1.6.4' "$evidence/qemu-version.txt"
  rc=0; "${smoke[@]}" > "$evidence/qemu-no-lease.txt" 2>&1 || rc=$?
  test "$rc" = 2
  grep -q 'requires the qualified inherited lease' "$evidence/qemu-no-lease.txt"
  test -z "$(find "$work/no-rom-home" -mindepth 1 -print -quit)"
  # No binary is retained or installed. Pending GPL/font notice review,
  # actual Lite sysroot, SDL2 lease KMS/GPU/ALSA and physical acceptance.
  printf '%s\n' 'ARM64 source/link and ROM-free CLI only; no Lite ABI/owner/gameplay/redistribution claim.' > "$evidence/qualification.txt"
  ;;
*) exit 2;;
esac

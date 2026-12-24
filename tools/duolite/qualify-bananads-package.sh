#!/usr/bin/env bash
# Exact native ARM64 library/ELF, not a firmware image or runtime admission.
set -euo pipefail
repo=$(cd "$(dirname "$0")/../.." && pwd)
[[ "$#" -ge 2 && "$#" -le 3 ]] || exit 2
br=$(realpath "$1"); out=$(realpath -m "$2"); mode=${3:-}
[[ "$mode" == "" || "$mode" == --configure-only ]] || exit 2
[[ "$out" != "$repo" && "$out" != "$br" && ! -e "$out" && ! -L "$out" ]] || exit 2
test "$(git -C "$br" rev-parse HEAD)" = 679b9ead7620bbf193620d1ebf56f53c1764d37a
mkdir -p "$out/tmp" "$out/evidence"
export TMPDIR="$out/tmp" LC_ALL=C
[[ -n "${BR2_DL_DIR:-}" && -n "${BR2_CCACHE_DIR:-}" ]] || { echo 'Specify dedicated download and compiler caches' >&2; exit 2; }
for p in "$BR2_DL_DIR" "$BR2_CCACHE_DIR"; do
    [[ -d "$p" && "$(realpath "$p")" == "$p" ]] || exit 2
done
[[ "$BR2_DL_DIR" != "$BR2_CCACHE_DIR" ]] || exit 2
cache_args=("BR2_DL_DIR=$BR2_DL_DIR" "BR2_CCACHE_DIR=$BR2_CCACHE_DIR")
brmake() { make -C "$br" O="$out/build" BR2_EXTERNAL="$repo/buildroot" "${cache_args[@]}" "$@"; }
brmake banana_duolite_defconfig
python3 - "$out/build/.config" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
rows=p.read_text().splitlines()
for key,val in {"BR2_BANANA_DUOLITE_BANANADS_NATIVE_PILOT":"y","BR2_PACKAGE_BANANADS":"y","BR2_BANANA_DUOLITE_BANANADS_PACKAGE_ONLY":"y","BR2_JLEVEL":"2"}.items():
    rows=[x for x in rows if not(x.startswith(key+"=") or x=="# "+key+" is not set")]
    rows.append(key+"="+val)
p.write_text("\n".join(rows)+"\n")
PY
brmake olddefconfig
for x in BR2_BANANA_DUOLITE_BANANADS_NATIVE_PILOT=y BR2_PACKAGE_BANANADS=y BR2_BANANA_DUOLITE_BANANADS_PACKAGE_ONLY=y BR2_JLEVEL=2; do
    grep -Fx "$x" "$out/build/.config"
done
brmake -s bananads-show-recursive-depends | tr ' ' '\n' | sed '/^$/d' | sort -u >"$out/evidence/recursive-dependencies.txt"
for p in libdrm alsa-lib zlib; do grep -Fx "$p" "$out/evidence/recursive-dependencies.txt"; done
if grep -Ei '^((linux|linux-headers)-firmware.*|linux|qcom-adreno-firmware|rocknix-extra-firmware|wireless-regdb|host-genimage|rootfs-.*|banana-ui|retroarch|libretro-.*|bananafront|drastic|superdrastic|banana-gbads|banana-sdl3.*)$' "$out/evidence/recursive-dependencies.txt"; then
    echo 'Unexpected image, firmware or unrelated runtime dependency' >&2; exit 1
fi
brmake -s printvars VARS='DL_DIR BR2_CCACHE_DIR BANANADS_SOURCE BANANADS_MELONDS_VERSION BANANADS_SITE' >"$out/evidence/cache-paths.txt"
grep -Fx "DL_DIR=$BR2_DL_DIR" "$out/evidence/cache-paths.txt"
grep -Fx "BR2_CCACHE_DIR=$BR2_CCACHE_DIR" "$out/evidence/cache-paths.txt"
grep -Fx 'BANANADS_SOURCE=b735f96b3acf8bfaba12004c7a7d53a3e95d5355.tar.gz' "$out/evidence/cache-paths.txt"
grep -Fx 'BANANADS_MELONDS_VERSION=906e9ebb27da8c6a715cd7abab4abfe8a8d29427' "$out/evidence/cache-paths.txt"
cp "$out/build/.config" "$out/evidence/resolved.config"
git -C "$repo" rev-parse HEAD >"$out/evidence/repo-head.txt"
git -C "$br" rev-parse HEAD >"$out/evidence/buildroot-head.txt"
[[ "$mode" != --configure-only ]] || exit 0
free_kb() { df -Pk "$out" | awk 'END {print $4}'; }
[[ $(free_kb) -ge $((10*1024*1024)) ]] || { echo 'At least 10 GiB free required for dedicated native package stage' >&2; exit 1; }
command -v qemu-aarch64 >/dev/null
command -v setsid >/dev/null
brmake bananads-source >"$out/evidence/download.log" 2>&1
printf '%s  %s\n' \
  c8abb26cacaead1f86e0680981b1301224c0841e9dd923db257e9c36e3ca4a38 "$BR2_DL_DIR/bananads/b735f96b3acf8bfaba12004c7a7d53a3e95d5355.tar.gz" \
  5edcd49fe593df24e47f29eb27636c8c4d3698dc21ac224697708a8fcd9ea262 "$BR2_DL_DIR/bananads/906e9ebb27da8c6a715cd7abab4abfe8a8d29427.tar.gz" | sha256sum -c | tee "$out/evidence/source-hashes.txt"
# Explicit package target only: never make all, target-finalize, or rootfs.
setsid make -C "$br" O="$out/build" BR2_EXTERNAL="$repo/buildroot" "${cache_args[@]}" -j2 bananads >"$out/evidence/build.log" 2>&1 &
pid=$!
trap 'kill -TERM -- "-$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true' EXIT
while kill -0 "$pid" 2>/dev/null; do
    if [[ $(free_kb) -lt $((500*1024)) ]]; then
        echo 'Stopping own package build: less than 500 MiB free' >&2; exit 1
    fi
    sleep 2
done
wait "$pid"
trap - EXIT
g="$out/build/build/bananads-b735f96b3acf8bfaba12004c7a7d53a3e95d5355/bananads/buildroot-build"
# CMake package out-of-source build directory is under the package's source SUBDIR.
if [[ ! -f "$g/bananads" ]]; then
    g="$out/build/build/bananads-b735f96b3acf8bfaba12004c7a7d53a3e95d5355/buildroot-build"
fi
root="$out/build/target"
test ! -e "$root/usr/bin/bananads" && test ! -e "$root/usr/share/banana/duolite/bananads-native-pilot"
test ! -e "$root/usr/share/drastic" && test ! -e "$root/usr/lib/superdrastic"
test ! -e "$root/etc/banana/update-enabled"
test ! -d "$out/build/images" || test -z "$(ls -A "$out/build/images")"
mkdir -m700 "$out/rom-free"
for f in bananads bananads-tests; do
    test -f "$g/$f" && test ! -L "$g/$f"
    readelf -h "$g/$f" | tee "$out/evidence/$f.elf.txt" | grep -E 'Machine:.*AArch64'
    readelf -d "$g/$f" >"$out/evidence/$f.dynamic.txt"
done
grep -F 'libdrm.so' "$out/evidence/bananads.dynamic.txt"
grep -F 'libasound.so' "$out/evidence/bananads.dynamic.txt"
(
    cd "$out/rom-free"
    timeout 30 qemu-aarch64 -L "$root" -E LD_LIBRARY_PATH="$root/lib:$root/usr/lib" "$g/bananads" --version | tee "$out/evidence/version.txt"
    grep -Fx 'BananaDS 0.1.0' "$out/evidence/version.txt"
    timeout 180 qemu-aarch64 -L "$root" -E LD_LIBRARY_PATH="$root/lib:$root/usr/lib" "$g/bananads-tests" | tee "$out/evidence/rom-free-tests.txt"
    grep -Fx 'all BananaDS host tests passed' "$out/evidence/rom-free-tests.txt"
    test -z "$(ls -A)"
)
native="$repo/buildroot/board/duolite/bananads-native"
python3 -B "$repo/system/tests/duolite-nds-save-lock-test.py" | tee "$out/evidence/nds-save-lock.txt"
cxx="$out/build/host/bin/aarch64-linux-g++"
[[ -x "$cxx" && "$("$cxx" -dumpmachine)" == aarch64-* ]]
# RawTx opens "/" then descends with relative openat. QEMU's target
# prefix rewrites "/" but not relative path components; use an ARM64
# static fixture and disable that prefix, without weakening RawTx.
"$cxx" -std=c++17 -Wall -Wextra -Werror -O2 -static -I"$native" \
    "$native/test-save-transaction.cpp" -o "$out/rom-free/native-save-transaction"
readelf -h "$out/rom-free/native-save-transaction" | tee "$out/evidence/native-save-transaction.elf.txt" | grep -E 'Machine:.*AArch64'
readelf -l "$out/rom-free/native-save-transaction" >"$out/evidence/native-save-transaction.program-headers.txt"
if grep -Eq '^[[:space:]]*INTERP([[:space:]]|$)' "$out/evidence/native-save-transaction.program-headers.txt"; then
    echo 'Static transaction fixture unexpectedly has PT_INTERP' >&2; exit 1
fi
(
    cd "$out/rom-free"
    timeout 180 qemu-aarch64 -L / ./native-save-transaction | tee "$out/evidence/native-save-transaction.txt"
    test -z "$(find . -mindepth 1 ! -name native-save-transaction -print)"
)
dest="$out/transfer"; mkdir -m700 "$dest"
# Private nonbootable evidence, no runnable ELF or proprietary binary transfer.
cp "$out/evidence/"{repo-head.txt,buildroot-head.txt,recursive-dependencies.txt,cache-paths.txt,source-hashes.txt,version.txt,rom-free-tests.txt,bananads.elf.txt,bananads.dynamic.txt,bananads-tests.elf.txt,bananads-tests.dynamic.txt} "$dest/"
sha256sum "$g/bananads" "$g/bananads-tests" >"$dest/compiled-elf-sha256.txt"
cp "$out/evidence/"{nds-save-lock.txt,native-save-transaction.txt,native-save-transaction.elf.txt,native-save-transaction.program-headers.txt} "$dest/"

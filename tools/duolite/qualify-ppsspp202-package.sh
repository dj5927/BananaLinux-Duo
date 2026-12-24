#!/usr/bin/env bash
# Exact libretro ARM64 package build, not an image/owner/OTA qualification.
set -euo pipefail
repo=$(cd "$(dirname "$0")/../.." && pwd)
test "$#" -ge 2 && test "$#" -le 3 || { echo "usage: $0 PINNED_BUILDROOT OUTPUT_DIR [--configure-only]" >&2; exit 2; }
br=$(realpath "$1")
out=$(realpath -m "$2")
mode=${3:-}
[[ "$mode" == "" || "$mode" == --configure-only ]] || exit 2
[[ "$out" != "$repo" && "$out" != "$br" && ! -e "$out" ]] || { echo 'Use a fresh dedicated output directory.' >&2; exit 2; }
test "$(git -C "$br" rev-parse HEAD)" = 679b9ead7620bbf193620d1ebf56f53c1764d37a
mkdir -p "$out/tmp" "$out/evidence"
export TMPDIR="$out/tmp" LC_ALL=C
cache_args=()
if [[ -n "${BR2_DL_DIR:-}" || -n "${BR2_CCACHE_DIR:-}" ]]; then
    [[ -n "${BR2_DL_DIR:-}" && -n "${BR2_CCACHE_DIR:-}" ]] || { echo 'Specify both dedicated cache directories.' >&2; exit 2; }
    for p in "$BR2_DL_DIR" "$BR2_CCACHE_DIR"; do
        [[ -d "$p" && "$(realpath "$p")" == "$p" ]] || { echo 'Use existing canonical cache paths.' >&2; exit 2; }
    done
    cache_args=("BR2_DL_DIR=$BR2_DL_DIR" "BR2_CCACHE_DIR=$BR2_CCACHE_DIR")
fi
brmake() { make -C "$br" O="$out/build" BR2_EXTERNAL="$repo/buildroot" "${cache_args[@]}" "$@"; }
brmake banana_duolite_defconfig
# Prove the default remains dormant before opt-in.
grep -Fx '# BR2_PACKAGE_LIBRETRO_PPSSPP202 is not set' "$out/build/.config"
# Replace only these existing Kconfig assignments; preserve the actual Lite
# graphics dependencies and all toolchain settings. Do not run make all/target-finalize.
python3 - "$out/build/.config" <<'PY'
import sys
from pathlib import Path
p=Path(sys.argv[1])
rows=p.read_text().splitlines()
wanted={"BR2_PACKAGE_LIBRETRO_PPSSPP202":"y", "BR2_JLEVEL":"2"}
for key,value in wanted.items():
    rows=[s for s in rows if not(s.startswith(key+"=") or s=="# "+key+" is not set")]
    rows.append(key+"="+value)
p.write_text("\n".join(rows)+"\n")
PY
brmake olddefconfig
grep -Fx 'BR2_PACKAGE_LIBRETRO_PPSSPP202=y' "$out/build/.config"
grep -Fx 'BR2_PACKAGE_HAS_LIBGLES=y' "$out/build/.config"
grep -Fx 'BR2_JLEVEL=2' "$out/build/.config"
grep -Fx 'BR2_PACKAGE_FFMPEG=y' "$out/build/.config"
grep -Fx 'BR2_PACKAGE_FFMPEG_SWSCALE=y' "$out/build/.config"
grep -Fx '# BR2_PACKAGE_FFMPEG_NONFREE is not set' "$out/build/.config"
grep -Fx '# BR2_PACKAGE_FFMPEG_GPL is not set' "$out/build/.config"
! grep -Fx 'BR2_PACKAGE_BANANA_PPSSPP_SA202=y' "$out/build/.config"
brmake -s libretro-ppsspp202-show-recursive-depends | tr ' ' '\n' | sed '/^$/d' | sort -u > "$out/evidence/recursive-dependencies.txt"
for p in mesa3d-adreno ffmpeg freetype libpng libzip zstd libzlib retroarch; do grep -Fx "$p" "$out/evidence/recursive-dependencies.txt"; done
if grep -Ex 'linux|linux-firmware|rocknix-extra-firmware|wireless-regdb|host-genimage|rootfs-[a-z0-9-]+' "$out/evidence/recursive-dependencies.txt"; then
    echo 'Unexpected image/kernel/firmware dependency; stopping.' >&2
    exit 1
fi
if [[ ${#cache_args[@]} -ne 0 ]]; then
    brmake -s printvars VARS='DL_DIR BR2_CCACHE_DIR' > "$out/evidence/cache-paths.txt"
    grep -Fx "DL_DIR=$BR2_DL_DIR" "$out/evidence/cache-paths.txt"
    grep -Fx "BR2_CCACHE_DIR=$BR2_CCACHE_DIR" "$out/evidence/cache-paths.txt"
fi
cp "$out/build/.config" "$out/evidence/resolved.config"
git -C "$repo" rev-parse HEAD > "$out/evidence/repo-head.txt"
git -C "$br" rev-parse HEAD > "$out/evidence/buildroot-head.txt"
if [[ "$mode" == --configure-only ]]; then exit 0; fi
# Dedicated fresh runner disk only; never compose a root or image.
free_kb() { df -Pk "$out" | awk 'END {print $4}'; }
[[ $(free_kb) -ge $((12*1024*1024)) ]] || { echo 'At least 12 GiB free required.' >&2; exit 1; }
command -v qemu-aarch64 >/dev/null
command -v setsid >/dev/null
guarded_make(){
    local goal=$1 log=$2
    shift 2
    setsid make -C "$br" O="$out/build" BR2_EXTERNAL="$repo/buildroot" "${cache_args[@]}" -j2 "$@" "$goal" > "$out/evidence/$log" 2>&1 &
    local pid=$!
    trap "kill -TERM -- -$pid 2>/dev/null || true; wait $pid 2>/dev/null || true" EXIT
    while kill -0 "$pid" 2>/dev/null; do
        [[ $(free_kb) -ge $((500*1024)) ]] || { echo 'Stopped own build: low disk' >&2; exit 1; }
        sleep 2
    done
    wait "$pid"
    trap - EXIT
}
brmake -s printvars VARS='LIBRETRO_PPSSPP202_DL_DIR LIBRETRO_PPSSPP202_SOURCE FFMPEG_DL_DIR FFMPEG_SOURCE' > "$out/evidence/sources-vars.txt"
# Exact verified git4 export now has a normal Buildroot hash. Keep the
# fresh source directory for the independent recursive checkout verification.
archive=libretro-ppsspp202-facf1f401c5fe1cf56c66463352c80ec1f2f7419-git4.tar.gz
grep -Fx "LIBRETRO_PPSSPP202_SOURCE=$archive" "$out/evidence/sources-vars.txt"
[[ -n "${BR2_DL_DIR:-}" && ! -e "$BR2_DL_DIR/libretro-ppsspp202" && ! -L "$BR2_DL_DIR/libretro-ppsspp202" ]] || {
    echo 'Git-export qualification requires a fresh source directory.' >&2; exit 1;
}
guarded_make libretro-ppsspp202-source source.log
python3 -B "$repo/buildroot/board/duolite/verify-ppsspp202-package.py" source "$out/evidence" "$out/build"
guarded_make libretro-ppsspp202 build.log
guarded_make libretro-ppsspp202-legal-info legal-info.log
src="$out/build/build/libretro-ppsspp202-facf1f401c5fe1cf56c66463352c80ec1f2f7419"
# The actual Buildroot external-toolchain wrapper is aarch64-linux-gcc.
# Do not pick an unverified host compiler or an unrelated sysroot.
host=$(realpath "$out/build/host")
tc="$host/bin/aarch64-linux-gcc"
test -x "$tc"
case "$(realpath "$tc")" in "$host/"*) ;; *) echo 'Target compiler escapes host' >&2; exit 1 ;; esac
case "$("$tc" -dumpmachine)" in aarch64-*) ;; *) echo 'Target compiler is not AArch64' >&2; exit 1 ;; esac
sysroot=$(realpath "$("$tc" -print-sysroot)")
case "$sysroot" in "$host/"*) ;; *) echo 'Foreign target sysroot' >&2; exit 1 ;; esac
test -f "$sysroot/usr/include/stdio.h"
# Verify every target provider reached by the actual PPSSPP DT_NEEDED graph,
# including libxcb/X11 transitives. No host or staging library is imported.
python3 -B "$repo/tools/tests/test-duolite-ppsspp202-rpath.py"
guarded_make host-patchelf patchelf.log
python3 -B "$repo/tools/duolite/qualify-ppsspp202-rpath.py" "$out/build" "$out/evidence" "$sysroot"
"$tc" -O2 -Wall -Wextra -Werror -I"$src/libretro/libretro-common/include" \
    "$repo/buildroot/board/duolite/test-ppsspp202-runtime.c" -ldl -o "$out/evidence/probe"
readelf -W -h "$out/evidence/probe" > "$out/evidence/probe-elf.txt"
grep -Eq 'Class:[[:space:]]+ELF64' "$out/evidence/probe-elf.txt"
grep -Eq 'Machine:[[:space:]]+AArch64' "$out/evidence/probe-elf.txt"
python3 -B "$repo/buildroot/board/duolite/verify-ppsspp202-package.py" runtime "$out/evidence" "$out/build" --qemu "$(command -v qemu-aarch64)"
rm "$out/evidence/probe"
printf '%s\n' 'PACKAGE ONLY: no graphics context or owner proof, no image/OTA.' > "$out/evidence/QUALIFICATION-ONLY.txt"

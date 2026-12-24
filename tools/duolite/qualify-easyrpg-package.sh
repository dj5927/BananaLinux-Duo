#!/usr/bin/env bash
# Exact native ARM64 package build, not an image/owner/OTA qualification.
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
# Replace only these existing Kconfig assignments; preserve the actual Lite
# SDL driver and all toolchain settings. Do not run make all/target-finalize.
python3 - "$out/build/.config" <<'PY'
import sys
from pathlib import Path
p=Path(sys.argv[1])
rows=p.read_text().splitlines()
wanted={"BR2_PACKAGE_DUO_EASYRPG_PLAYER":"y", "BR2_JLEVEL":"2"}
for key,value in wanted.items():
    rows=[s for s in rows if not(s.startswith(key+"=") or s=="# "+key+" is not set")]
    rows.append(key+"="+value)
p.write_text("\n".join(rows)+"\n")
PY
brmake olddefconfig
grep -Fx 'BR2_PACKAGE_DUO_EASYRPG_PLAYER=y' "$out/build/.config"
grep -Fx 'BR2_PACKAGE_DUO_EASYRPG_LIBLCF=y' "$out/build/.config"
grep -Fx 'BR2_JLEVEL=2' "$out/build/.config"
brmake -s duo-easyrpg-player-show-recursive-depends | tr ' ' '\n' | sed '/^$/d' | sort -u > "$out/evidence/recursive-dependencies.txt"
for p in mesa3d-adreno sdl2 duo-easyrpg-liblcf icu; do grep -Fx "$p" "$out/evidence/recursive-dependencies.txt"; done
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
# A fresh Mesa/ICU/SDL dependency build is substantial: do not try to run on
# a nearly-full shared machine. Stop only our own build process group.
free_kb() { df -Pk "$out" | awk 'END {print $4}'; }
[[ $(free_kb) -ge $((10*1024*1024)) ]] || { echo 'At least 10 GiB free required for a fresh package stage.' >&2; exit 1; }
command -v qemu-aarch64 >/dev/null
command -v setsid >/dev/null
setsid make -C "$br" O="$out/build" BR2_EXTERNAL="$repo/buildroot" "${cache_args[@]}" -j2 duo-easyrpg-player > "$out/evidence/build.log" 2>&1 &
pid=$!
trap 'kill -TERM -- "-$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true' EXIT
while kill -0 "$pid" 2>/dev/null; do
    if [[ $(free_kb) -lt $((500*1024)) ]]; then
        echo 'Package stage stopped: less than 500 MiB free.' >&2
        exit 1
    fi
    sleep 2
done
wait "$pid"
trap - EXIT
# The witnessed Buildroot target wrapper must emit a static AArch64 ELF.
compiler=$(python3 -B "$repo/tools/duolite/validate-target-cxx.py" "$out/build/host" "$out/evidence")
target_cxx=${compiler%%$'\n'*}
target_sysroot=${compiler#*$'\n'}
# The exact same Buildroot freetype provider escapes to staging libbz2 in
# run 51486357079. Remove only that proven staging RPATH before QEMU;
# never bypass the target-only loader closure guard.
brmake -j2 host-patchelf > "$out/evidence/host-patchelf.log" 2>&1
python3 -B "$repo/tools/duolite/qualify-package-rpath.py" "$out/build" "$out/evidence" "$target_sysroot" libfreetype.so.6
python3 -B "$repo/buildroot/board/duolite/verify-easyrpg-package-only.py" \
    "$out/build/target" "$out/evidence" --qemu "$(command -v qemu-aarch64)"
python3 -B "$repo/system/tests/duolite-easyrpg-loop-fixture.py" \
    --player-source "$out/build/build/duo-easyrpg-player-409a0bff37f0049f93286ee2019d851301eb7506" \
    --cxx "$(command -v c++)"
python3 -B "$repo/system/tests/duolite-easyrpg-loop-fixture.py" \
    --player-source "$out/build/build/duo-easyrpg-player-409a0bff37f0049f93286ee2019d851301eb7506" \
    --cxx "$target_cxx" --qemu "$(command -v qemu-aarch64)"
printf '%s\n' 'PACKAGE ONLY; no DRM/audio/input owner proof, no image/OTA.' > "$out/evidence/QUALIFICATION-ONLY.txt"

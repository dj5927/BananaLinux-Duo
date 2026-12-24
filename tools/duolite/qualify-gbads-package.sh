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
for key,val in {"BR2_PACKAGE_BANANA_GBADS":"y","BR2_JLEVEL":"2"}.items():
    rows=[x for x in rows if not(x.startswith(key+"=") or x=="# "+key+" is not set")]
    rows.append(key+"="+val)
p.write_text("\n".join(rows)+"\n")
PY
brmake olddefconfig
for x in BR2_PACKAGE_BANANA_GBADS=y BR2_PACKAGE_BANANA_GBADS_MGBA=y BR2_PACKAGE_SDL2=y BR2_JLEVEL=2; do
    grep -Fx "$x" "$out/build/.config"
done
brmake -s banana-gbads-show-recursive-depends | tr ' ' '\n' | sed '/^$/d' | sort -u >"$out/evidence/recursive-dependencies.txt"
for p in banana-gbads-mgba sdl2 libdrm mesa3d-adreno; do grep -Fx "$p" "$out/evidence/recursive-dependencies.txt"; done
if grep -Ei '^((linux|linux-headers)-firmware.*|linux|qcom-adreno-firmware|rocknix-extra-firmware|wireless-regdb|host-genimage|rootfs-.*|banana-ui|retroarch|libretro-.*|bananafront|bananads|banana-sdl3.*)$' "$out/evidence/recursive-dependencies.txt"; then
    echo 'Unexpected image, firmware or unrelated runtime dependency' >&2; exit 1
fi
brmake -s printvars VARS='DL_DIR BR2_CCACHE_DIR BANANA_GBADS_SOURCE BANANA_GBADS_MGBA_SOURCE BANANA_GBADS_SITE BANANA_GBADS_MGBA_SITE' >"$out/evidence/cache-paths.txt"
grep -Fx "DL_DIR=$BR2_DL_DIR" "$out/evidence/cache-paths.txt"
grep -Fx "BR2_CCACHE_DIR=$BR2_CCACHE_DIR" "$out/evidence/cache-paths.txt"
grep -Fx 'BANANA_GBADS_SOURCE=banana-gbads-2b7130a3b9499c699ca67a2714766ed409339a89.tar.gz' "$out/evidence/cache-paths.txt"
grep -Fx 'BANANA_GBADS_MGBA_SOURCE=banana-gbads-mgba-143adf5aa2a60c6036810b0cd72445e13d74b0e6.tar.gz' "$out/evidence/cache-paths.txt"
cp "$out/build/.config" "$out/evidence/resolved.config"
git -C "$repo" rev-parse HEAD >"$out/evidence/repo-head.txt"
git -C "$br" rev-parse HEAD >"$out/evidence/buildroot-head.txt"
[[ "$mode" != --configure-only ]] || exit 0
free_kb() { df -Pk "$out" | awk 'END {print $4}'; }
[[ $(free_kb) -ge $((10*1024*1024)) ]] || { echo 'At least 10 GiB free required for dedicated native package stage' >&2; exit 1; }
command -v qemu-aarch64 >/dev/null
command -v setsid >/dev/null
# Explicit package target only: never make all, target-finalize, or rootfs.
setsid make -C "$br" O="$out/build" BR2_EXTERNAL="$repo/buildroot" "${cache_args[@]}" -j2 banana-gbads >"$out/evidence/build.log" 2>&1 &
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
g="$out/build/build/banana-gbads-2b7130a3b9499c699ca67a2714766ed409339a89"
m="$out/build/build/banana-gbads-mgba-143adf5aa2a60c6036810b0cd72445e13d74b0e6"
c="$out/build/host/bin/aarch64-linux-gcc"
[[ -x "$c" && "$("$c" -dumpmachine)" == aarch64-* ]]
q=$(command -v qemu-aarch64)
python3 -B "$repo/system/tests/gbads-lite-compile-guard.py" "$g" "$out/guard-host"
python3 -B "$repo/system/tests/gbads-lite-compile-guard.py" "$g" "$out/guard-arm" "$c"
mkdir "$out/guard-arm/fixture"
"$q" "$out/guard-arm/paths" "$out/guard-arm/fixture"
# Real source path tests with exact same built libmgba, not a ROM/game.
python3 -B "$repo/tools/duolite/verify-gbads-package.py" "$out" --qemu "$q" --transfer "$out/transfer"

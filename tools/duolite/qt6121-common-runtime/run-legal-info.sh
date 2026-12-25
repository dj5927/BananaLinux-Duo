#!/bin/bash
# SPDX-License-Identifier: MIT
# Run only from an isolated network namespace, unprivileged, on the new
# native local runtime candidate. Named legal-info only: no compile.
set -Eeuo pipefail
[[ $# == 4 && $(id -u) != 0 && $(readlink /proc/self/ns/net) != "$4" ]] || exit 78
br=$(realpath "$1"); out=$(realpath "$2"); src=$(realpath "$3")
[[ "$out" != "$src" && "$out" != "$br" && -d "$out/dl" && -s "$out/.config" &&
   -f "$out/runtime-source-plan.json" && -f "$out/runtime-archive-receipt.json" &&
   ! -e "$out/legal-info" && ! -e "$out/runtime-legal-info.log" && ! -e "$out/runtime-legal.exit" ]] || exit 78
mapfile -t roots < <(python3 -B - "$out" <<'PY'
import hashlib,json,pathlib,sys
p=pathlib.Path(sys.argv[1]); plan=p/'runtime-source-plan.json'; actual=p/'runtime-archive-receipt.json'
j=json.loads(plan.read_text()); a=json.loads(actual.read_text())
allowed=['qt6base','qt6multimedia','qt6shadertools','mesa3d-adreno','vulkan-loader','vulkan-tools','xkeyboard-config']
assert j['roots'] in (allowed,allowed+['ffmpeg']) and a['plan_sha256']==hashlib.sha256(plan.read_bytes()).hexdigest()
assert {k:v['sha256'] for k,v in j['archives'].items()}=={k:v['sha256'] for k,v in a['archives'].items()}
dl=(p/'dl').resolve(strict=True)
for k,v in a['archives'].items():
    f=dl/k
    assert f.is_file() and f.resolve(strict=True)==f and f.is_relative_to(dl) and f.stat().st_size==v['bytes']
    with f.open('rb') as stream: assert hashlib.file_digest(stream,'sha256').hexdigest()==v['sha256']
for k in j['roots']: print(k+'-all-legal-info')
PY
)
[[ ${#roots[@]} == 7 || ${#roots[@]} == 8 ]] || exit 78
rc=0
umask 077
model=$(python3 -B -c 'import json,sys; print(json.load(open(sys.argv[1]))["model"])' "$out/runtime-source-plan.json")
goals=(legal-info-prepare "${roots[@]}")
extra=()
if [[ "$model" == sm7750 ]]; then
    [[ ${#roots[@]} == 7 ]] || exit 78
    extra=(BR2_CMAKE_CANDIDATES= SM7750_QT_RUNTIME_OPT_IN=source-legal-only-v1)
    goals=(sm7750-common-qt-runtime-legal-info)
elif [[ "$model" != lite ]]; then exit 78; fi
make -C "$br" O="$out" BR2_EXTERNAL="$src/buildroot" BR2_DL_DIR="$out/dl" \
  BR2_CCACHE_DIR="$out/ccache" BR2_PRIMARY_SITE= BR2_BACKUP_SITE= -j1 \
  "${extra[@]}" "${goals[@]}" > "$out/runtime-legal-info.log" 2>&1 || rc=$?
printf '%s\n' "$rc" > "$out/runtime-legal.exit"
exit "$rc"

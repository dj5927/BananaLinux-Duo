#!/bin/bash
# Validate both shared roots with the existing mock ALSA controls only.
set -euo pipefail
broker=$(realpath "$(dirname "$0")/../../sm7750/audio/broker126")
toolchains=("$PWD"/../sm-full-sa-local-lock-v3-plan*/out/host/bin/aarch64-linux-gcc)
test "${#toolchains[@]}" = 1
export CC="${toolchains[0]}"
tmp_script=$(mktemp)
trap 'rm -f "$tmp_script"' EXIT
sed -e 's|^here=.*|here=$1|' -e 's|sm125/|sm131/|g' "$broker/check.sh" >"$tmp_script"
grep -q 'sm131/' "$tmp_script"
bash "$tmp_script" "$broker"

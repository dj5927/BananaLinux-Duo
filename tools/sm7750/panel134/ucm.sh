#!/bin/bash
set -euo pipefail
ucm=$(realpath "$(dirname "$0")/../audio/ucm132")
tmp_script=$(mktemp)
trap 'rm -f "$tmp_script"' EXIT
sed -e 's|^here=.*|here=$1|' -e 's|sm131/|sm134/|g' "$ucm/check.sh" >"$tmp_script"
grep -q 'sm134/' "$tmp_script"
bash "$tmp_script" "$ucm"

#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp /dev/shm/menu184.XXXXXXXX)
trap 'rm -f "$tmp"' EXIT
sed 's|^here=.*|here=$1|;s|sm146/|sm183/|g' "$here/../lead155/menu.sh" >"$tmp"
sed -i '/^mkdir .*tmp.*src/i sed -i "s/--phase-trace/--require-clean --phase-trace/" "$tmp/integrated.sh"' "$tmp"
bash "$tmp" "$here/../lead155"

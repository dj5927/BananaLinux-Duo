#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
base="$here/../../sm7750/ps2/home93.sh"
awk '/^    ui .*homeid ps2/{exit} {print}' "$base" >"$tmp/run.sh"
grep -q -- '--script' "$tmp/run.sh"
cat >>"$tmp/run.sh" <<'RUN'
    ui selection-check
    echo "PASS $BANANA_BOARD $lang"
done
RUN
bash "$tmp/run.sh" sm134/A.sqfs "sm137-$1/ui/banana-ui"

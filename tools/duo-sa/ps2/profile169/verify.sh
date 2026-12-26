#!/bin/bash
set -euo pipefail
export TMPDIR=/dev/shm
here=$(dirname "$(realpath "$0")")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
ref=$here/../../../sm7750/psp/shared168
sed 's/sm168/sm169/g;s/sm155/sm168/g;s/files.sha256/shared.sha256/g;s/len(expected)==5/len(expected)==2/' "$ref/compare.sh" >"$work/compare.sh"
cp "$here/shared.sha256" "$work/"
unshare -m --propagation private bash "$work/compare.sh"
sed 's/168/169/g;s|"$here/../../slot-view|"$ref/../../slot-view|' "$ref/readback.sh" >"$work/readback.sh"
export ref
bash "$work/readback.sh"
sed -e 's/168/169/g;s/155/168/g' -e 's|^here=.*|here=$ref|' "$ref/recovery.sh" >"$work/recovery.sh"
bash "$work/recovery.sh"

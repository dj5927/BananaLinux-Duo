#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
ref=$here/../profile169
work=$(mktemp -d /dev/shm/profile183.XXXXXXXX)
trap 'rm -rf "$work"' EXIT
case ${1:-183} in
    182|183) shared=sm${1:-183};;
    *) exit 2;;
esac
sed "s/root-Profile169/root-Exit183/g;s/sm169/$shared/g;s/acd8821b569aa47d9ee96f6216efdfe459a8ccb708a12275d130e01d588c1f08/5b51b06161c554cd048d2966cb7c352a9df6fe13afffb1ea67e2163e9dbb245b/" "$ref/check.py" >"$work/check.py"
sed 's|^here=.*|here=$1|;s|"$here/check.py"|"$2/check.py"|' "$ref/check.sh" >"$work/check.sh"
bash "$work/check.sh" "$ref" "$work"

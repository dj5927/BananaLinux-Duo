#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
export profiles=$here/../../duo-sa/ps2/profile169
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
unshare -m --propagation private bash "$here/compare.sh"
hash=$(cut -d' ' -f1 "$here/ui.sha256")
sed -e 's/root-Profile169/root-Resume177/g' -e "s/acd8821b569aa47d9ee96f6216efdfe459a8ccb708a12275d130e01d588c1f08/$hash/g" "$profiles/check.py" >"$tmp/check.py"
sed -e 's|^here=.*|here=$profiles|' -e 's|"$here/check.py"|"$post170/check.py"|' "$profiles/check.sh" >"$tmp/check.sh"
post170=$tmp bash "$tmp/check.sh"
sed -e 's|^here=.*|here=$profiles|' -e 's/root-Profile169/root-Resume177/g;s/lite169/lite177/g' "$profiles/regression.sh" >"$tmp/regression"
bash "$tmp/regression"

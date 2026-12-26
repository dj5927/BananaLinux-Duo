#!/bin/bash
set -euo pipefail
export TMPDIR=/dev/shm
export guest176=$(dirname "$(realpath "$0")")
export audio170=$(realpath "$guest176/../route170")
tmp176=$(mktemp -d)
trap 'rm -rf "$tmp176"' EXIT
sed -e '/^export audio170=/d' -e '/^sha256sum .*banana-ui/r '"$guest176/build.inc" "$audio170/build.sh" >"$tmp176/build"
bash "$tmp176/build"

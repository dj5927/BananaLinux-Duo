#!/bin/bash
set -euo pipefail
export TMPDIR=/dev/shm
export server=$(realpath "$(dirname "$0")/../server154")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
sed 's|^here=.*|here=$server|;s|sm146/|sm169/|g' "$server/check.sh" >"$tmp/fake.sh"
unshare -m --propagation private bash "$tmp/fake.sh"

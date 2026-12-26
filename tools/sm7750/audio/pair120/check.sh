#!/bin/bash
# Run in a private mount namespace with trusted, offline A/B squashfs files.
set -euo pipefail
here=$(realpath "$(dirname "$0")")
tmp=$(mktemp -d)
cleanup() {
    for slot in B A; do
        if mountpoint -q "$tmp/$slot"; then umount "$tmp/$slot"; fi
        rmdir "$tmp/$slot"
    done
    rmdir "$tmp"
}
mkdir "$tmp/A" "$tmp/B"
trap cleanup EXIT
sha256sum -c <<'SUMS'
2ed24b7d961fb472a2e6162646dfc3aa4ad42c16a951ef68d6c0fe53a5ff2a7a  A.sqfs
efafd8e90b89dc1debe5cbfd99b80becb986988ed18af17f365333a613fcfcb3  B.sqfs
SUMS
for slot in A B; do
    mount -t squashfs -o ro,nodev,nosuid,loop "$slot.sqfs" "$tmp/$slot"
    bash "$here/../test-eliza.sh" "$tmp/$slot"
    bash "$here/../test-eliza.sh" "$tmp/$slot" --playback-only
done
python3 -B "$here/inventory.py" "$tmp/A" "$tmp/B" "$1" "$2"

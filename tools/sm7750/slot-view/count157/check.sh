#!/bin/bash
# Offline only. Discard all FAT edits together with the trial156 scratch tree.
set -euo pipefail
export TMPDIR=/dev/shm
here=$(dirname "$(realpath "$0")")
prev=$(realpath "$here/../trial156")
tmp=$(mktemp -d /dev/shm/openabl157.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
archive=$(realpath "$1")
echo "e2f200cb0bf0a459532959305ff881074e41ff1167c7ddeb7817e033d0ea2916  $archive" |sha256sum -c -
tar -xzf "$archive" --strip-components=1 -C "$tmp"
cc=("$PWD"/../lite-734*/work/out/host/bin/aarch64-linux-gcc)
(
 cd "$tmp"
 args=(-O2 -std=gnu11 -I. -ffunction-sections -fdata-sections -Wl,--gc-sections "$here/select.c" Core/{Bls,BootEntry}.c Base/*.c Host/Host.c)
 gcc "${args[@]}" -o pick
 "${cc[0]}" -static "${args[@]}" -o pick.arm
)
echo "8e021deac5527741b87109d77389445757dd57ac7ef0700d757d51e5c34e946e  $prev/entry.sh" |sha256sum -c -
sed 's|^here=.*|here=$1|' "$prev/entry.sh" >"$tmp/stage.sh"
echo 'python3 -B "$2/count.py" "$3"' >>"$tmp/stage.sh"
bash "$tmp/stage.sh" "$prev" "$here" "$tmp"

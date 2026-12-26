#!/bin/bash
# Offline only. Discard all FAT edits together with the trial156 scratch tree.
set -euo pipefail
export TMPDIR=/dev/shm
here=$(dirname "$(realpath "$0")")
prev=$(realpath "$here/../trial156")
tmp=$(mktemp -d /dev/shm/openabl158.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
archive=$(realpath "$1")
echo "e2f200cb0bf0a459532959305ff881074e41ff1167c7ddeb7817e033d0ea2916  $archive" |sha256sum -c -
tar -xzf "$archive" --strip-components=1 -C "$tmp"
cc=("$PWD"/../lite-734*/work/out/host/bin/aarch64-linux-gcc)
(
 cd "$tmp"
 args=(-O2 -std=gnu11 -I. -ffunction-sections -fdata-sections -Wl,--gc-sections "$here/../count157/select.c" Core/{Bls,BootEntry}.c Base/*.c Host/Host.c)
 gcc "${args[@]}" -o pick
 "${cc[0]}" -static "${args[@]}" -o pick.arm
)
echo "8e021deac5527741b87109d77389445757dd57ac7ef0700d757d51e5c34e946e  $prev/entry.sh" |sha256sum -c -
for src in "$prev/entry.py" "$here/../count157/"{count,evidence}.py; do
    sed 's/trial156/trial158/g' "$src" >"$tmp/$(basename "$src")"
done
sed 's|^here=.*|here=$1|; /pins.py/a python3 -B "$2/apply.py" boot
s|"$here/entry.py"|"$3/entry.py"|' "$prev/entry.sh" >"$tmp/stage.sh"
cat >>"$tmp/stage.sh" <<'END'
args=(-DSM7750_PID1_HASH -DLAB_SLOT=66 -O2 -Wall -Werror -Wno-unused-function -Iboot "$2/test.c")
gcc "${args[@]}" -o test-host
"$base"/../lite-734*/work/out/host/bin/aarch64-linux-gcc -I"$base/sm-loop21/uapi" -static "${args[@]}" -o test-arm
mkdir host arm
(cd host && ../test-host)
(cd arm && qemu-aarch64 -cpu cortex-a53 ../test-arm)
python3 -B "$3/count.py" "$3"
END
bash "$tmp/stage.sh" "$prev" "$here" "$tmp"

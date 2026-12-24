#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Exact source staging only; private ARMHF toolchain/launcher needs independent qualification.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
archive=$1
output=$2
rgds=$(CDPATH= cd -- "$here/../../../.." && pwd)/release-source/yabadabadoo
test ! -e "$output"
printf '%s  %s\n' 9b06f3090edb463d88f6e84a150145b59e0b2344deafbb2f27674c36572a7b86 "$archive" | sha256sum -c -
mkdir "$output"
tar -xzf "$archive" --strip-components=1 --directory="$output"
for p in banana-scsp-dsp.patch banana-vdp1-framebuffer-state.patch banana-vdp2-cram-mode0.patch;do
 case "$p" in
 banana-scsp-dsp.patch) hash=71ec0ffc90bc0659686569b5bd832e21dd5c061cf883e181fc70c949e72ba3c6;;
 banana-vdp1-framebuffer-state.patch) hash=0803f230f703826677efca1420860e504191f5882457ad117f143ef88118eff3;;
 banana-vdp2-cram-mode0.patch) hash=fb35fd47b48526f8cfc69d83a5e252cebca20158cec026e86c90ba7127121e1b;;
 esac
 printf '%s  %s\n' "$hash" "$rgds/$p" | sha256sum -c -
 (cd "$output";git apply --check "$rgds/$p";git apply "$rgds/$p")
done
test "$(git hash-object "$here/yaba-rocknix-armhf-toolchain.patch")" = 55c69f3c584d02d6f5a5cccec5c79a0861379d68
(cd "$output";git apply --check "$here/yaba-rocknix-armhf-toolchain.patch";git apply "$here/yaba-rocknix-armhf-toolchain.patch")
python3 -B "$here/test-rgds-yaba-fixes.py" "$output"

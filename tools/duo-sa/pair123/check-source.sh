#!/bin/bash
# Reconstruct the display changes on the developer's exact local source.
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
zip=$D/peel4/2.zip
patchfile=$P/tools/duo-peel/batch.patch
sha256sum -c <<SUM
4439a3d16fabb72188ec35530f0245613d716c691e31b95ac839c056d16e6fa7  $zip
5a3d09b866f3db5ff977f45cba433994964ba39c40b3e7e1dc040b5208bad4e7  $D/peel4/base.tar.gz
ea997af1f20187f82d27de34b5ee685249996281f5c1cc259ba0deccca0eb7a8  $patchfile
02898208a39c089516948f30264e4ccdcf21891827ba378a4c71167863d17af7  $P/tools/duo-sa/ps2/output/fused.patch
SUM
cd "$tmp"
unzip -p "$zip" Peel-DuoLite-Alpha-04-source.tar.gz >source.tar.gz
echo 'b1de3e16b0cac4798035a05358a2ec74316898f32dcf5af15d6b45cfc66824d9  source.tar.gz' |sha256sum -c -
tar -xzf source.tar.gz --strip-components=3 Peel-DuoLite-Alpha-04-source/platforms/duolite/{duo-layout.h,duo-gl.c,duo-output.h,test-gl.c}
patch --batch --forward --fuzz=0 -p1 <"$patchfile"
for f in duo-layout.h duo-gl.c duo-output.h test-gl.c;do cmp "$f" "$E/applied/$f";done
echo PASS-ALPHA04-SOURCE123

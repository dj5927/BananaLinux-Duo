#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
base=$here/../../../sm7750/slot-view
tmp=$(mktemp -d /dev/shm/replay182.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/replay"
ln -s "$(realpath "$base/accept159")" "$tmp/accept159"
cp "$base/replay180/"{check.sh,stage.py,prepare.py} "$tmp/replay/"
sed -i 's/sm169/sm183/g;s/sm168/sm182/g;s/168 + 169/182 + 183/g;s/Lab168/Lab182/g;s/592c74b44de6a0819307d4596c8cd1b13cf6eb84e90cc0c104de77e30be5ab1a/f50c08f1d5f318c65bbe91bec8a166341a1b6aa19b54168be351b7527e6855c8/;s/4239e32b653a4042989799231fbff65edb18bef7b80f8820c6514d5e78b91610/0689bfa92ec820cf71b1c64d1fabcb65d470e88fb0e1c60e62ef632bd3773d39/' "$tmp/replay/"*.py
sed -i 's/437522432/437522432/g;s/218761216/218761216/g;s/437522431/437522431/g' "$tmp/replay/stage.py"
python3 -B "$here/extent.py" "$tmp/replay/stage.py"
cat >"$tmp/replay/pins.sha256" <<'PINS'
cb83f6c0954b3d1d52174380af26f88a578d49fbf5735c3ed9d2762f1a028b0e  A.sqfs
0689bfa92ec820cf71b1c64d1fabcb65d470e88fb0e1c60e62ef632bd3773d39  B.sqfs
PINS
bash "$tmp/replay/check.sh"

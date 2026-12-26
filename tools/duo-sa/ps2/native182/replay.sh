#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
base=$here/../../../sm7750/slot-view
tmp=$(mktemp -d /dev/shm/replay182.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/replay"
ln -s "$(realpath "$base/accept159")" "$tmp/accept159"
cp "$base/replay180/"{check.sh,stage.py,prepare.py} "$tmp/replay/"
sed -i 's/sm169/sm182/g;s/sm168/sm169/g;s/168 + 169/169 + 182/g;s/Lab168/Lab169/g;s/592c74b44de6a0819307d4596c8cd1b13cf6eb84e90cc0c104de77e30be5ab1a/2cea063528a2351ca63d65f075bdd1fc737fe402a09399ce4128287eec34178d/;s/4239e32b653a4042989799231fbff65edb18bef7b80f8820c6514d5e78b91610/cb83f6c0954b3d1d52174380af26f88a578d49fbf5735c3ed9d2762f1a028b0e/' "$tmp/replay/"*.py
cat >"$tmp/replay/pins.sha256" <<'PINS'
4239e32b653a4042989799231fbff65edb18bef7b80f8820c6514d5e78b91610  A.sqfs
cb83f6c0954b3d1d52174380af26f88a578d49fbf5735c3ed9d2762f1a028b0e  B.sqfs
PINS
bash "$tmp/replay/check.sh"

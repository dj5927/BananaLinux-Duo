#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export ref=$here/../../../sm7750/psp/shared168
tmp=$(mktemp -d /dev/shm/profile169.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
sed 's|^here=.*|here=$ref|;s/sm168/sm169/g;s/sm155/sm168/g;s/PAIR168/PAIR169/
s/^7f75ed.*  B.sqfs/4239e32b653a4042989799231fbff65edb18bef7b80f8820c6514d5e78b91610  B.sqfs/
s/^c36dbd.*  A.sqfs/7f75edee57209921c9c1035a4768a393165a1164c2c946941a5034cf620c552e  A.sqfs/' "$ref/pair.sh" >"$tmp/pair.sh"
sed -e 's|"$here/../../slot-view"|"$ref/../../slot-view"|' \
    -e "s/'sm155','sm168'/'sm155','sm169'/;s/'sm146','sm155'/'sm146','sm168'/;s/Lab155.fat/Lab168.fat/;s/155 + 168/168 + 169/" \
    -e 's/5630ec00d01d5ebf5316581d8450e6a4725d3e85b600348bdb3d89742dd287ee/592c74b44de6a0819307d4596c8cd1b13cf6eb84e90cc0c104de77e30be5ab1a/' "$ref/trial.sh" >"$tmp/trial.sh"
bash "$tmp/pair.sh"
bash "$tmp/trial.sh"

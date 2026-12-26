#!/bin/bash
# Use the same private loader, mounts and model markers as the PS2 home test.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
base="$here/../ps2/home93.sh"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
awk '/^    ui .*homeid ps2/{exit} {print}' "$base" >"$tmp/run.sh"
grep -q -- '--script' "$tmp/run.sh"
cat >>"$tmp/run.sh" <<'RUN'
    ui shared-options-check
    test "$(find "$out" -name '*-options.png' -size +0c|wc -l)" = 6
    test ! -e "$out/data/sa-quick.conf"
    grep -Fxq '7073322f466978747572652e69736f.ps2_resolution = 1' "$out/data/rpg-per-game.conf"
    grep -Fxq '7073322f466978747572652e69736f.ee_cycle_rate = 0' "$out/data/rpg-per-game.conf"
    grep -Fxq '7073322f466978747572652e69736f.ee_cycle_skip = 0' "$out/data/rpg-per-game.conf"
    grep -Fxq '7073322f466978747572652e69736f.turbo_speed = 1.5' "$out/data/rpg-per-game.conf"
    echo "PASS $BANANA_BOARD $lang 6 panels"
done
RUN
cmp sm134/ui/src/settings_gamepanel.cpp probe134/ui/src/settings_gamepanel.cpp
bash "$tmp/run.sh" sm134/A.sqfs probe134/ui/banana-ui
bash "$base" sm134/A.sqfs sm134/direct
echo PASS134

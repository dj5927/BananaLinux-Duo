set -euo pipefail
here=$(realpath "$(dirname "$0")")
tmp=$(mktemp -d)
r=$tmp/root
mkdir "$r"
mount -t squashfs -o ro,loop,nodev,nosuid A.sqfs "$r"
trap 'umount "$r" && rm -rf "$tmp"' EXIT
dir=/usr/lib/banana/sm7750-easyrpg
cmp direct "$r/usr/bin/banana-ui"
for file in guard easyrpg/easyrpg-player;do cmp "engine/${file##*/}" "$r$dir/$file";done
(cd "$r$dir/easyrpg/lib" && sha256sum -c "$here/libs.sha256")
bash "$here/check.sh" "$r" ui/src "$tmp/scan"
# Exercise the packaged settings/storage code with a probe replacing the player.
h=$r/usr/libexec/banana
cp "$h"/{standalone_storage.py,emulator-defaults} "$tmp"
echo 'set -eu; sys=easyrpg; entry=$1; exe=easyrpg-player; R=$MOCKDIR' >"$tmp/run"
sed -n '/^D=\${BANANA_RPG_DATA/,$p' "$h/run-easyrpg" >>"$tmp/run"
export MOCKDIR="$tmp" BANANA_RPG_LOG=0 BANANA_RPG_DATA="$tmp/data"
cd "$tmp"
mkdir -p easyrpg data/banana data/roms/easyrpg
cat >easyrpg/easyrpg-player <<'EOF'
#!/bin/sh
echo "$BANANA_RPG_FILENAME_ENCODING" >"$MOCKDIR/encoding"
printf '%s\n' "$@" >"$MOCKDIR/args"
EOF
chmod +x easyrpg/easyrpg-player
printf 'easyrpg.encoding = 949\neasyrpg.filename_encoding = 949\neasyrpg.scale = aspect\n' >data/banana/emulator-defaults.conf
printf '%s.scale = integer\n' "$(printf 한글|od -An -tx1|tr -d ' \n')" >data/banana/rpg-per-game.conf
probe(){
    local rom="$tmp/data/roms/easyrpg/$1"
    touch "$rom"
    BANANA_GAME_KEY="$2" sh run "$rom" >launch.log || { cat launch.log >&2;return 1; }
    test "$(cat encoding)" = 949
    grep -A1 -x -- --encoding args|grep -qx 949
    grep -A1 -x -- --scaling args|grep -qx "$3"
    awk '/^--save-path$/{getline;print}' args
}
probe 한글.zip 한글 integer >one
probe 다른게임.easyrpg 다른게임 nearest >two
probe 한글.zip 한글 integer >again
test -s one && test -s two && ! cmp -s one two || exit 1
cmp one again
echo READBACK118-PASS

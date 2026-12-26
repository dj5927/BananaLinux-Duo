#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for kind in lite shared;do
    mkdir "$tmp/$kind"
    cp "$here/../../lite-options.h" "$tmp/$kind/"
    if [[ $kind == shared ]];then src=sm137-release/ui/src;else src=ui142/src;fi
    cp "$src"/{settings.cpp,settings_gamepanel.cpp} "$tmp/$kind/"
    python3 -B "$here/apply.py" "$tmp/$kind" "$kind"
done
cmp "$tmp/lite/lite-options.h" "$tmp/shared/lite-options.h"
sed 's/==4/==5/g;s/i<4/i<5/g' "$here/../options160/options.cpp" >"$tmp/options.cpp"
args=(-O2 -Wall -Werror -std=c++17 -I"$tmp/lite" "$tmp/options.cpp")
g++ "${args[@]}" -o "$tmp/menu"
../lite-734*/work/out/host/bin/aarch64-linux-g++ -static "${args[@]}" -o "$tmp/menu.arm"
"$tmp/menu" >"$tmp/options"
qemu-aarch64 -cpu cortex-a53 "$tmp/menu.arm" >"$tmp/arm"
cmp "$tmp/options" "$tmp/arm"
python3 -IB "$here/check.py" "$tmp/options" "$tmp/profiles"
echo "358f925a148ee3c88a947d16493446328e6eeae91b741cccbac57b627202799b  ps98/final/banana_owner_profile.h" |sha256sum -c -
args=(-O2 -Wall -Werror -std=c++17 -Ips98/final "$here/native.cpp")
g++ "${args[@]}" -o "$tmp/native"
../lite-734*/work/out/host/bin/aarch64-linux-g++ -static "${args[@]}" -o "$tmp/native.arm"
"$tmp/native" <"$tmp/profiles"
qemu-aarch64 -cpu cortex-a53 "$tmp/native.arm" <"$tmp/profiles"

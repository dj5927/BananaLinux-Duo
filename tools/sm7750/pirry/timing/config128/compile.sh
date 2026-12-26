#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
for target in lite shared; do
    if [[ $target == lite ]];then
        src=(../lite-pirry-owner*/source)
        cc=(../lite-734*/work/out/host/bin/aarch64-linux-g++)
    else
        src=(../sm-full-sa-gbads-cmake-retry-copy*/out/build/banana-pirry*)
        cc=(../sm-full-sa-local-lock-v3-plan*/out/host/bin/aarch64-linux-g++)
    fi
    test "${#src[@]}" = 1 && test "${#cc[@]}" = 1 || exit 2
    path=$src/yabause/src/retro_arena
    inc=$src/banana-deps/json/single_include
    echo "d54ff1a91122dc835a4c6cc684f6d94e8b9872909a4679a9db6b21c0a788ac5e  $path/Preference.cpp" | sha256sum -c -
    echo "ce6b5610a051ec6795fa11c33854abebb086f0fd67c311f5921c3c07f9531b44  $inc/nlohmann/json.hpp" | sha256sum -c -
    "$cc" -O1 -std=c++17 -I"$inc" -I"$path" "$here/read.cpp" "$path/Preference.cpp" -o "sat128/$target"
done

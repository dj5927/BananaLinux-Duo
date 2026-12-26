#!/bin/bash
set -euo pipefail
cd pad127
grep -qx PASS127 test.log
echo '1b0a4a6be7fa9983dd303db01c8f51d24ea763c448ac365fda3121cbef271bc0  src/sound.cpp' |sha256sum -c -
mkdir obj
for file in main input settings_gamepanel carts;do
    cmp ../pad125/src/$file.cpp src/$file.cpp
    cp ../pad125/obj/$file.o obj/
done
python3 -B build.py "$PWD/obj"
sha256sum banana-ui

#!/bin/bash
# Existing private build workspace, new output directories only.
set -euo pipefail
here=$(realpath "$(dirname "$0")")
mkdir pad121 sm121 sm121/ui
cp -a audio103/{src,rnds,third_party} pad121/
cp -a sm118/ui/{src,rnds,third_party,rc-obj,duo-menu-obj} sm121/ui/
cp sm118/build.py sm121/
sed 's/RPG118/Pad121/g' sm118/compile.sh >sm121/compile.sh
cp inspect106/build.py pad121/
for dir in pad121 sm121/ui;do
    python3 -B "$here/apply.py" "$dir/src"
    python3 -B "$here/test-watch.py" "$dir/src"
done
mkdir replay121
cp -a pad121/{src,build.py,rnds,third_party} replay121/
(
    cd replay121
    patch -p1 <"$here/../evdev/replay106.patch"
    python3 -B "$here/inject-test.py"
)
for dir in pad121 replay121;do
    (cd "$dir" && mkdir obj && python3 -B build.py "$PWD/obj")
done
(
    cd sm121
    bash compile.sh
    bash "$P/tools/sm7750/ps2/home93.sh" ../sm120/A.sqfs direct >home.log 2>&1
    echo HOME121-PASS >>home.log
)
(
    cd replay121
    unshare -m --propagation private bash "$here/qa.sh" "$1" ../sm120/A.sqfs "$2" >test.log 2>&1
)

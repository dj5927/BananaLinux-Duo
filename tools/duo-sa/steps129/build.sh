#!/bin/bash
# Run in an isolated build tree with the 125 and 127 inputs.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
mkdir pad129 sm129 sm129/ui replay129
cp -a pad127/{src,rnds,third_party,build.py} pad129/
cp -a sm125/ui/{src,rnds,third_party,rc-obj,duo-menu-obj} sm129/ui/
cp -a replay125/{src,rnds,third_party,build.py} replay129/
cp sm125/build.py sm129/
sed 's/Pad125/Step129/g' sm125/compile.sh >sm129/compile.sh
for p in pad129 sm129/ui replay129;do
    python3 -B "$here/apply.py" "$p/src"
done
(cd pad129;mkdir obj;python3 -B build.py "$PWD/obj";sha256sum banana-ui)
(cd sm129;bash compile.sh)
cd replay129
python3 -B "$here/replay.py"
mkdir obj
python3 -B build.py "$PWD/obj"
cache=/mnt/g/Duo-Front-raw-cache18
unshare -m --propagation private bash "$here/../ps2/reconnect121/qa.sh" "$cache/root-Priority127.squashfs" "$cache/Lab125.sqfs" "$PWD/../inspect106/mode-hat" >test.log 2>&1
for sys in psp saturn dreamcast duckstation;do
    test "$(grep -c "PASS horizontal SA $sys$" test.log)" -ge 12
done

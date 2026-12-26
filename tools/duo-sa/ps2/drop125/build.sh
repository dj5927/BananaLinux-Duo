#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
mkdir pad125 sm125 sm125/ui pad125/obj
cp -a pad121/{src,build.py,rnds,third_party} pad125/
cp -a sm121/ui/{src,rnds,third_party,rc-obj,duo-menu-obj} sm125/ui/
sed "s/'src\/main.cpp',/'src\/input.cpp','src\/main.cpp',/;s/len(files)==6/len(files)==7/" sm121/build.py > sm125/build.py
sed 's/Pad121/Pad125/g' sm121/compile.sh >sm125/compile.sh
for base in pad125 sm125/ui;do
    python3 -B "$here/apply.py" "$base/src"
    python3 -B "$here/test.py" "$base/src"
done
(cd pad125 && python3 -B build.py "$PWD/obj" && sha256sum banana-ui)
(cd sm125 && bash compile.sh)

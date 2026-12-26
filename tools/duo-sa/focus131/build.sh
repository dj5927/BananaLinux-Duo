#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
mkdir pad131 sm131 sm131/ui
cp -a pad129/{src,rnds,third_party,build.py} pad131/
cp -a sm129/ui/{src,rnds,third_party,rc-obj,duo-menu-obj} sm131/ui/
cp sm129/build.py sm131/
sed 's/Step129/Focus131/g' sm129/compile.sh >sm131/compile.sh
for p in pad131 sm131/ui;do
    python3 -B "$here/apply.py" "$p/src"
done
(cd pad131;mkdir obj;python3 -B build.py "$PWD/obj";sha256sum banana-ui)
(cd sm131;bash compile.sh)

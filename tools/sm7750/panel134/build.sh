#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
mkdir sm134 sm134/ui
cp -a sm131/ui/{src,rnds,third_party,rc-obj,duo-menu-obj} sm134/ui/
cp sm131/build.py sm134/
sed 's/Focus131/Panel134/g' sm131/compile.sh >sm134/compile.sh
python3 -B "$here/apply.py" sm134/ui/src
(cd sm134;bash compile.sh)

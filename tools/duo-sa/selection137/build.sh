#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
case "$1" in old|fixed|release) ;; *) exit 1;;esac
lite=lite137-$1
sm=sm137-$1
mkdir "$lite" "$sm" "$sm/ui" "$lite/obj"
cp -a pad131/{src,rnds,third_party,build.py} "$lite/"
cp pad131/obj/{sound-a1,carts,input}.o "$lite/obj/"
cp -a sm134/ui/{src,rnds,third_party,rc-obj,duo-menu-obj} "$sm/ui/"
cp -a probe134/ui/obj "$sm/ui/"
sed 's@pool.map(compile_one,files)@pool.map(compile_one,[c for c in files if c[-1] in ("src/main.cpp","src/settings_gamepanel.cpp")])@' sm134/build.py >"$sm/build.py"
for src in "$lite/src" "$sm/ui/src";do
    if [[ $1 != old ]];then python3 -B "$here/apply.py" "$src";fi
    if [[ $1 != release ]];then
        python3 -B - "$src" "$here/probe.inc" <<'PY'
import pathlib,sys
root,probe=map(pathlib.Path,sys.argv[1:])
for name,key,add in [('main.cpp','        else if (op == "fork-standalone-style-check")',probe.read_text()),
                     ('settings.h','        bool ownerPageOpen()', '        int testRow() const {return gSaRow;}\n')]:
    p=root/name
    s=p.read_text()
    assert s.count(key)==1
    p.write_text(s.replace(key,add+key))
PY
    fi
done
(cd "$lite";python3 -B build.py "$PWD/obj")
(cd "$sm";python3 -B build.py)
sha256sum "$lite/banana-ui" "$sm/ui/banana-ui"

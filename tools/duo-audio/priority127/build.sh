#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
mkdir pad127
cp -a pad125/{src,rnds,third_party,build.py} pad127/
python3 -B "$here/apply.py" pad127/src/sound.cpp
unshare -m --propagation private bash "$here/run.sh" >pad127/test.log 2>&1
echo PASS127 >>pad127/test.log

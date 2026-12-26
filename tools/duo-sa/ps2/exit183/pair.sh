#!/bin/bash
set -euo pipefail
export P TMPDIR=/dev/shm
here=$(dirname "$(realpath "$0")")
for f in image shared;do
    unshare -m --propagation private bash "$here/$f.sh" >"${f}183.log" 2>&1 && echo DONE >>"${f}183.log" || exit 1
    if [[ $f == image ]];then bash "$here/post.sh" >post183.log 2>&1;fi
done
python3 -B "$here/installed.py"
bash "$here/controller.sh"
bash "$here/verify.sh" >verify183.log 2>&1
echo PAIR183-PASS

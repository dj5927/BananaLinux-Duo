#!/bin/bash
set -eu
for i in 1 2 3 4 5;do
    order="1 0"
    if [ "$i" -ge 3 ];then order="0 1";fi
    for mode in $order;do
        log=pair-$i-$mode.log
        test ! -e "$log"
        SDL71_CANDIDATE=$mode TEST_FRAMES=960 unshare --mount --propagation private bash test.sh "$1" "$2" >"$log" 2>&1 || echo failed >>"$log"
    done
done
python3 -B report.py 5

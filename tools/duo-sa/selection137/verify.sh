#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
mkdir -p selection137
for test in test shared;do
    before=selection137/$test-before.log
    after=selection137/$test-after.log
    if unshare -m --propagation private bash "$here/$test.sh" old >"$before" 2>&1;then exit 1;fi
    grep -F 'FAIL disabled touch sys=ps2 row=1 focus=1' "$before"
    unshare -m --propagation private bash "$here/$test.sh" fixed >"$after" 2>&1
    n=2
    if [[ $test == shared ]];then n=4;fi
    for sys in ps2 psp dreamcast saturn duckstation gameandwatch;do
        test "$(grep -c "PASS selection $sys$" "$after")" -eq "$n"
    done
    echo "PASS $test $((n*6))"
done

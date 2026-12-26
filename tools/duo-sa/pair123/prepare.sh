#!/bin/bash
set -euo pipefail
mkdir lite123 sm123
(
    cd lite123
    mkdir root readback
    cp -a ../lite122/{*.py,*.sha256,*.patch,*.h,lite-cores.json,engine,ps2,qa-ota,profile-arm,neon,test-surface,qa.sh,image.sh} .
    sed -i 's/Perf122/Pair123/g;s/0\.8\.0\.122-beta7/0.8.0.123-beta7/g;s/0\.8\.0\.121-beta7/0.8.0.122-beta7/g' image.sh compose.py
    sed -i "s#receipt=dict(perf122=#receipt=dict(ps2_123=sha('../perf-pair/lite2/armsx2-sdl'),peel123=sha('../perf-pair/peel-duolite/runtime/peel'),pair123=sha('pair-stage.py'),perf122=#" compose.py
    sed -i 's@cmp ps2/armsx2-sdl@cmp ../perf-pair/lite2/armsx2-sdl@' image.sh
    cp "$Y/stage.py" pair-stage.py
    python3 -B -c 'compile(open("compose.py").read(),"compose.py","exec")'
)
(
    cd sm123
    mkdir root boot
    cp ../sm122/boot/*.{h,c,sh} boot/
    cp ../sm122/{esp.py,pins.py,verify-data-image.py,verify-esp.py,image.py,qa98.sh,integrated.sh,profile.sh,profiles.py,pack.sh} .
    sed -i 's/Lab122/Lab123/g;s/sm122/sm123/g;s/Pad122/Pad123/g;s/lab-122/lab-123/g;s/trial122/trial123/g;s/QA122-/QA123-/g;s/LAB122-/LAB123-/g' boot/build.sh esp.py pins.py verify-esp.py image.py qa98.sh pack.sh
    ln -s ../sm122/A.sqfs B.sqfs
    ln -s ../sm-launch48/data.exfat .
)

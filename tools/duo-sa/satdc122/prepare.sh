#!/bin/bash
# Existing private build tree with 121 artifacts. Use fresh directories.
set -euo pipefail
mkdir lite122 sm122
(
    cd lite122
    mkdir root readback
    cp -a ../lite121/{*.py,*.sha256,*.patch,*.h,lite-cores.json,engine,ps2,qa-ota,profile-arm,neon,test-surface,qa.sh,image.sh} .
    sed -i 's/Pad121/Perf122/g;s/0\.8\.0\.121-beta7/0.8.0.122-beta7/g;s/0\.8\.0\.113-beta7/0.8.0.121-beta7/g' image.sh compose.py
    sed -i "s/receipt=dict(reconnect121=/receipt=dict(perf122=sha('perf-stage.py'),reconnect121=/" compose.py
    cp "$X/stage.py" perf-stage.py
    sed -i 's@cmp ../p12d/sat.so@cmp ../perf-satdc/lite-overlay/usr/lib/banana/owner-saturn-test/libSDL2-2.0.so.0@' qa.sh
)
(
    cd sm122
    mkdir root boot
    cp ../sm121/boot/*.{h,c,sh} boot/
    cp ../sm121/{esp.py,pins.py,verify-data-image.py,verify-esp.py,image.py,qa98.sh,integrated.sh,profile.sh,profiles.py,pack.sh} .
    sed -i 's/121/122/g' boot/build.sh esp.py pins.py verify-esp.py image.py qa98.sh pack.sh
    ln -s ../sm121/A.sqfs B.sqfs
    ln -s ../sm-launch48/data.exfat .
)

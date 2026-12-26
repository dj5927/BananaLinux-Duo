#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
cache=/mnt/g/Duo-Front-raw-cache18
mkdir replay125
cp -a pad125/{src,build.py,rnds,third_party} replay125/
cd replay125
patch -p1 <"$here/../evdev/replay106.patch"
python3 -B "$here/../reconnect121/inject-test.py"
python3 -B - <<'PY'
from pathlib import Path
p=Path('src/main.cpp')
s=p.read_text()
anchor='                    // Drop the F release as the old controller disappears.'
if s.count(anchor)!=1:
    raise ValueError('unexpected test tree')
p.write_text(s.replace(anchor,'''                    if(!fnEdge(true))return 2;
                    input_event dropped[3]{};
                    dropped[0].type=EV_SYN;dropped[0].code=SYN_DROPPED;
                    dropped[1].type=EV_KEY;dropped[1].code=BTN_START;dropped[1].value=1;
                    dropped[2].type=EV_SYN;dropped[2].code=SYN_REPORT;
                    if(write(pipeFd[1],dropped,sizeof dropped)!=sizeof dropped)return 2;
                    int unexpected=0;
                    replay.readMonitored(pipeFd[0],[&](const InputEvent&){++unexpected;},-1,true);
                    if(unexpected || !replay.rescanDue())return 2;
                    settings.ownerPadDetached();
                    if(!settings.ownerPageOpen() || settings.ownerPs2Ready || settings.saQuickSlot()!=3)return 2;
                    logf("PASS PS2 overflow ignored stale START and retained selection");
'''+anchor))
PY
mkdir obj
python3 -B build.py "$PWD/obj"
unshare -m --propagation private bash "$here/../reconnect121/qa.sh" "$cache/root-Ota124.squashfs" "$cache/Lab123.sqfs" "$PWD/../inspect106/mode-hat"

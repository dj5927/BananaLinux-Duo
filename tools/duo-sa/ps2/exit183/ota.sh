#!/bin/bash
# Local test endpoint and disposable slots only.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
ota=$here/../../../duolite/front-ota/transport130/ota.sh
testfile=$(mktemp /dev/shm/transport183.XXXXXXXX)
trap 'rm -f "$testfile"' EXIT
sed "s|^here=.*|here=$here|;s|../pair124/replay.py|offline.py|" "$ota" >"$testfile"
ota=$testfile
grep -qx Exit183-PASS lite183/image.log
(cd /mnt/g/Duo-Front-Exit183-PRIVATE-1226 && sha256sum -c SHA256SUMS.txt)
for start in 182 152;do
    for attempt in {1..120};do
        if [[ $(awk '/^MemAvailable:/{print $2}' /proc/meminfo) -gt 6291456 ]];then break;fi
        sleep 3
    done
    if [[ $start == 182 ]];then bash "$ota" --installed-182;else bash "$ota" --installed-152-to-183;fi
    echo "PASS $start to 183"
done

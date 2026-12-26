#!/bin/bash
# Local test endpoint and disposable slots only.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
ota=$here/../../duolite/front-ota/transport130/ota.sh
grep -qx Pairs179-PASS lite179/image.log
(cd /mnt/g/Duo-Front-Pairs179-PRIVATE-1226 && sha256sum -c SHA256SUMS.txt)
for start in 177 152;do
    if [[ $start == 177 ]];then bash "$ota" --installed-177;else bash "$ota" --installed-152-to-179;fi
    echo "PASS $start to 179"
done

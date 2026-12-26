#!/bin/bash
# Local test endpoint and disposable slots only.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
ota=$here/../transport130/ota.sh
grep -qx Writer181-PASS lite181/image.log
(cd /mnt/g/Duo-Front-Writer181-PRIVATE-1226 && sha256sum -c SHA256SUMS.txt)
for start in 179 152;do
    if [[ $start == 179 ]];then bash "$ota" --installed-179;else bash "$ota" --installed-152-to-181;fi
    echo "PASS $start to 181"
done

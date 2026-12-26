#!/bin/bash
# Local test endpoint and disposable slots only.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
ota=$here/../../duolite/front-ota/transport130/ota.sh
grep -qx Resume177-PASS lite177/image.log
(cd /mnt/g/Duo-Front-Resume177-PRIVATE-1226 && sha256sum -c SHA256SUMS.txt)
for start in 176 152;do
    if [[ $start == 176 ]];then bash "$ota" --installed-176;else bash "$ota" --installed-152-to-177;fi
    echo "PASS $start to 177"
done

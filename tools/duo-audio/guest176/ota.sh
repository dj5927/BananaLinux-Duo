#!/bin/bash
# Local test endpoint and disposable slots only.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
ota=$here/../../duolite/front-ota/transport130/ota.sh
grep -qx Guest176-PASS lite176/image.log
(cd /mnt/g/Duo-Front-Guest176-PRIVATE-1226 && sha256sum -c SHA256SUMS.txt)
for start in 170 152;do
    if [[ $start == 170 ]];then bash "$ota" --installed-170;else bash "$ota" --installed-152-to-176;fi
    echo "PASS $start to 176"
done

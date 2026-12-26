#!/bin/bash
# Local test endpoint and disposable slots only.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
ota=$here/../../../duolite/front-ota/transport130/ota.sh
grep -qx Profile169-PASS lite169/image.log
(cd /mnt/g/Duo-Front-Profile169-PRIVATE-1226 && sha256sum -c SHA256SUMS.txt)
for start in 167 152;do
    if [[ $start == 167 ]];then bash "$ota" --installed-167;else bash "$ota" --installed-152-to-169;fi
    echo "PASS $start to 169"
done

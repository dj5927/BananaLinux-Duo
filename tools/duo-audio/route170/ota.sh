#!/bin/bash
# Local test endpoint and disposable slots only.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
ota=$here/../../duolite/front-ota/transport130/ota.sh
grep -qx Route170-PASS lite170/image.log
(cd /mnt/g/Duo-Front-Route170-PRIVATE-1226 && sha256sum -c SHA256SUMS.txt)
for start in 169 152;do
    if [[ $start == 169 ]];then bash "$ota" --installed-169;else bash "$ota" --installed-152-to-170;fi
    echo "PASS $start to 170"
done

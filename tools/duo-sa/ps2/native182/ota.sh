#!/bin/bash
# Local test endpoint and disposable slots only.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
ota=$here/../../../duolite/front-ota/transport130/ota.sh
grep -qx Native182-PASS lite182/image.log
(cd /mnt/g/Duo-Front-Native182-PRIVATE-1226 && sha256sum -c SHA256SUMS.txt)
for start in 181 152;do
    if [[ $start == 181 ]];then bash "$ota" --installed-181;else bash "$ota" --installed-152-to-182;fi
    echo "PASS $start to 182"
done

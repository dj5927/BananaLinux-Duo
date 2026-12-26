#!/bin/bash
# Post-build checks on the private files only. Never contact a release endpoint.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
dir=/mnt/g/Duo-Front-Strip166-PRIVATE-1226
grep -qx Strip166-PASS lite166/image.log
(cd "$dir";sha256sum -c SHA256SUMS.txt)
cmp "$here/raw.sha256" "$dir/RAW-SHA256.txt"
(cd /mnt/g/Duo-Front-raw-cache18;sha256sum -c "$here/raw.sha256")
bash "$here/../../duolite/front-ota/transport130/ota.sh" --installed-165
echo PASS-OTA166

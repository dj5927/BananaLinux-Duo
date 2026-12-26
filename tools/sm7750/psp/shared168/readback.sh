#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
out=/mnt/g/Duo-Front-SM7750-Lab168-PRIVATE-1226
(cd "$out" && sha256sum -c SHA256SUMS.txt)
python3 -B "$here/../../slot-view/readback94.py" "$out"/*.img.gz sm168/lab-receipt.json
echo READBACK168

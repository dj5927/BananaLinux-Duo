#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
python3 -B "$here/test-length.py"
bash "$here/profile.sh"
python3 -B "$here/receipts.py"
bash "$here/replay.sh" >replay183.log 2>&1
bash "$here/ota.sh" >ota183.log 2>&1
echo REHEARSAL183-PASS

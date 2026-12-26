#!/bin/bash
set -eu
here=$(realpath "$(dirname "$0")")
mkdir lite121
cd lite121
mkdir root readback
cp -a ../lite113/{*.py,*.sha256,*.patch,*.h,lite-cores.json,engine,ps2,qa-ota,profile-arm,neon,test-surface,qa.sh,image.sh,menu104.sh} .
cp "$here/apply.py" reconnect.py
ln -s ../pad121/banana-ui .
sed -i 's/Sat113/Pad121/g' compose.py image.sh menu104.sh
sed -i 's@../audio103/banana-ui@../pad121/banana-ui@' qa.sh
sed -i "s/89ebbf5fcfadfcf189d9e1af4c2f232fb571419b9a1dc58c7440b476549aba66/bf9cc00e426b7497333384ed50cebcbe9b8df832ad877bdf1ad67443c692cb12/;s/receipt=dict(variant=/receipt=dict(reconnect121=sha('reconnect.py'),variant=/; /data\['source_receipt_sha256'\]=/i data['release']='0.8.0.121-beta7'" compose.py
python3 -B "$here/release.py"

set -eu
export TMPDIR=/dev/shm
unshare --mount --propagation private bash profileB.sh >profileB.log 2>&1
here=$PWD
for lab in audio75/reproduce audio76;do
 cd "$D/$lab"
 TEST_FRAMES=960 unshare --mount --propagation private bash "$here/integrated.sh" "$here/B.sqfs" "$D/lite-layout51/root/usr/share/banana/front-audio/client.conf" >"$here/${lab%%/*}B.log" 2>&1
done
cd "$here"
python3 -B ../audio75/publish/check.py audio75B.log
echo QA120-B-PASS

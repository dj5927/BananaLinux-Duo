set -eu
sha256sum -c <<'SUMS'
2ed24b7d961fb472a2e6162646dfc3aa4ad42c16a951ef68d6c0fe53a5ff2a7a  A.sqfs
efafd8e90b89dc1debe5cbfd99b80becb986988ed18af17f365333a613fcfcb3  B.sqfs
SUMS
for m in retroid-duo retroid-duo-lite-plus;do
 for slot in A B;do
 (cd ../sm-preload28;unshare --mount --propagation private bash preflight.sh ../sm120/$slot.sqfs "$m")
 done
done
source pack.sh

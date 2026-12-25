. ./env.sh
base=$PWD
(cd "$SRC";sha256sum -c "$base/sources.sha256")
while read -r digest file;do tar -xf "$SRC/$file";done <sources.sha256

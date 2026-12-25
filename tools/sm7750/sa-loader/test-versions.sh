#!/bin/bash
set -euo pipefail
ulimit -c 0
image=$(realpath "${1:?supply a trusted Lab48 A squashfs}")
test -f "$image"
if [[ ${2:-} != --private ]]; then
    exec unshare --mount --net --propagation private bash "$0" "$image" --private
fi
cd "$(dirname "$0")"
test "$(sha256sum "$image" | cut -d' ' -f1)" = d396be47ceb5d620d0270cf5274d2a863ae297dd30911ee1a12e72c47a7f2ab9
d=$(mktemp -d)
cleanup(){
 if mountpoint -q "$d/root";then umount -R "$d/root" || return 1;fi
 rm -rf -- "$d"
}
trap cleanup EXIT
mkdir "$d/root"
mount -t squashfs -o ro,nodev,nosuid,loop "$image" "$d/root"
cp check-readback.py sa-deps.json "$d/"
chmod 711 "$d"
cd "$d"
p=root/usr/lib/banana/offline-abi
python3 -B check-readback.py root
test "$(stat -c '%u:%a' "$p")" = 0:700
if setpriv --reuid 1000 --regid 1000 --clear-groups test -x "$p";then exit 1;fi
echo 'Baseline private offline directory inaccessible to UI as expected'
cp -a "$p" scratch
test -z "$(find scratch ! -type d ! -type f -print -quit)"
chown -R 0:0 scratch
find scratch -type d -exec chmod 755 {} +
find scratch -type f -exec chmod 644 {} +
for q in scratch/*;do if [ -d "$q" ];then chmod 755 "$q/${q##*/}";fi;done
mount --bind scratch "$p"
mount -o remount,bind,ro,nodev,nosuid "$p"
setpriv --reuid 1000 --regid 1000 --clear-groups python3 -B check-readback.py root
echo 'PASS offline read-only private scratch, uid 1000'
mkdir host
cp -L /usr/bin/qemu-aarch64 /lib64/ld-linux-x86-64.so.2 /lib/x86_64-linux-gnu/libgcc_s.so.1 $(ldd /usr/bin/qemu-aarch64|awk '/=> \//{print $3}') host/
mount --bind host root/mnt
mount -o remount,bind,ro,nodev,nosuid root/mnt
mount -t tmpfs -o size=24m,mode=1777,nodev,nosuid,noexec tmpfs root/tmp
for name in PPSSPPSDL armsx2-sdl duckstation-nogui yabasanshiro;do
    folder=/usr/lib/banana/offline-abi/$name
    arg=--version
    if [ "$name" = duckstation-nogui ];then arg=-version;fi
    mkdir "root/tmp/$name"
    chown 1000:1000 "root/tmp/$name"
    echo "PROBE $name"
    status=0
    timeout -k 1 18 env -i PATH=/usr/bin:/bin HOME="/tmp/$name" TMPDIR=/tmp LC_ALL=C \
      /usr/sbin/chroot --userspec=1000:1000 --groups=1000 root \
      /mnt/ld-linux-x86-64.so.2 --library-path /mnt /mnt/qemu-aarch64 \
      -cpu cortex-a53 -E LD_LIBRARY_PATH="$folder:/usr/lib:/lib" "$folder/$name" "$arg" || status=$?
    echo "EXIT $name $status"
    case "$name:$status" in
        duckstation-nogui:1) echo 'Expected inert DuckStation build, no gameplay' ;;
        PPSSPPSDL:0|armsx2-sdl:0|yabasanshiro:0) ;;
        *) exit 1 ;;
    esac
done

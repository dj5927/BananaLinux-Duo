#!/bin/bash
set -euo pipefail
export TMPDIR=/dev/shm
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d)
mkdir "$tmp/root"
trap 'if mountpoint -q "$tmp/root";then umount "$tmp/root" || exit 1;fi;rm -rf "$tmp"' EXIT
mount -t squashfs -o loop,ro,nodev,nosuid "/mnt/g/Duo-Front-raw-cache18/root-$1.squashfs" "$tmp/root"
cat >"$tmp/python3" <<END
#!/bin/sh
exec qemu-aarch64 -L "$tmp/root" "$tmp/root/usr/bin/python3" "\$@"
END
chmod 755 "$tmp/python3"
"$tmp/python3" -I -B -S -c 'import os, sys; print(sys.version,sys.prefix);assert hasattr(os,"pwrite") and hasattr(os,"pread")'
writer=/mnt/g/Duo-Front-raw-cache18/writer181
if [[ $1 == Writer181 ]];then writer=$tmp/root/usr/libexec/banana;fi
PATH="$tmp:$PATH" /usr/bin/python3 -B "$here/test.py" "$writer"
if [[ $1 == Writer181 ]];then
    PATH="$tmp:$PATH" /usr/bin/python3 -B "$here/full.py" "$writer"
fi

#!/bin/bash
set -euo pipefail
ulimit -c 0
v=$(realpath "$(dirname "$0")")
if [[ $# == 1 ]];then
    for id in retroid-duo retroid-duo-lite-plus;do
        unshare -m --propagation private bash "$0" "$1" "$id"
    done
    exit
fi
tmp=$(mktemp -d)
r=$tmp/root
mkdir "$r" "$tmp"/{upper,base,work}
mount -t squashfs -o loop,ro,nodev,nosuid "$1" "$tmp/base"
mount -t overlay overlay -o "lowerdir=$tmp/base,upperdir=$tmp/upper,workdir=$tmp/work" "$r"
mount -t proc -o ro,nosuid,nodev,noexec proc "$r/proc"
trap 'umount "$r/proc" && umount "$r" && umount "$tmp/base" && rm -rf "$tmp"' EXIT
mkdir -p "$r/run/banana" "$r/data/roms/dreamcast" "$r/mnt"
chown 1000:1000 "$r/run/banana"
printf '%s\n' "$2" > "$r/etc/banana/board"
touch "$r/data/roms/dreamcast/한글.chd"
qemu=$(command -v qemu-aarch64)
cp -L "$qemu" /lib64/ld-linux-x86-64.so.2 /lib/x86_64-linux-gnu/libgcc_s.so.1 "$r/mnt/"
while read -r lib;do cp -L "$lib" "$r/mnt/";done < <(ldd "$qemu"|awk '/=> \//{print $3}')
gcc -static -O2 -Wall -Werror "$v/mock.c" -o "$tmp/mock"
gcc -O2 -Wall -Werror -I"$v/../dc115" "$v/test-pair.c" -o "$tmp/test"
cp "$tmp/mock" "$r/usr/libexec/banana/sm7750/dc/guest"
"$tmp/test" "$r" "$2"

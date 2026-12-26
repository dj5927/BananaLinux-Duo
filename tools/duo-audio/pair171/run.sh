#!/bin/bash
# Run inside a private mount namespace, without changing other tasks' affinity.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
tmp=$(mktemp -d)
result=$(realpath -m "$1")
mkdir "$result"
trap 'if mountpoint -q "$tmp/root";then umount "$tmp/root" || exit 1;fi;rm -rf "$tmp"' EXIT
mkdir "$tmp/root"
root=$tmp/root
export graph=$(realpath "$here/../../sm7750/audio/graph")
export audio170=$(realpath "$here/../route170")
export CXX=$(echo "$PWD"/../lite-734*/work/out/host/bin/aarch64-linux-g++)
export CC=${CXX%g++}gcc
mount -t squashfs -o loop,ro,nodev,nosuid /mnt/g/Duo-Front-raw-cache18/root-Route170.squashfs "$root"
sed -e '/^graph=/d;/^for n in /,$d' \
    -e '/^"\$CC" .*client.c/i python3 -B "$audio170/tag.py" "$graph/sdl3/client.c"' \
    -e 's|"$graph/sdl3/client.c" -lSDL3|tagged.c -lSDL3|' "$here/../lite79/replay.sh" >"$tmp/build"
for n in 169 170;do
    mkdir "$tmp/$n" "$tmp/run$n"
    cp -a ui142/src "$tmp/$n"
    ln -s "$PWD/ui142/"{rnds,third_party} "$tmp/$n/"
    python3 -B "$here/../lead165/apply.py" "$tmp/$n/src"
    if [[ $n == 170 ]];then python3 -B "$audio170/apply.py" "$tmp/$n/src";fi
    (cd "$tmp/run$n";bash "$tmp/build" "$root" "$tmp/$n")
done
for f in client handoff.py graph.py menu.cpp;do cmp "$tmp/run169/$f" "$tmp/run170/$f";done
export PLUGIN="$root/usr/lib/alsa-lib" SDL71_CANDIDATE=1 TEST_FRAMES=960
for i in {1..6};do
    order="169 170"
    if ((i%2==0));then order="170 169";fi
    for n in $order;do
        file="$result/$i-$n.log"
        (cd "$tmp/run$n";taskset -c 0-2 python3 -Bu graph.py "$root" "$root" "$root/usr/share/pipewire" --handoff --phase-trace --cold "$root/usr/share/banana/front-audio/client.conf") >"$file" 2>&1 || echo failed >>"$file"
        echo "finished $i $n"
    done
done
status=0
for n in 169 170;do
    echo "version $n"
    python3 -B "$graph/sdl3/startup/check.py" "$result/"*-"$n".log || { echo "failed $n";status=1; }
done
exit "$status"

#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
mkdir test127
cd test127
mkdir root
mount -t squashfs -o loop,ro,nodev,nosuid /mnt/g/Duo-Front-raw-cache18/root-Pad125.squashfs root
trap 'umount root' EXIT
export CXX=$(echo ../../lite-734*/work/out/host/bin/aarch64-linux-g++)
bash "$here/test.sh" root ../pad125 ../pad127
bash "$here/cold.sh" root ../pad125 ../pad127

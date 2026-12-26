#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cache=/mnt/g/Duo-Front-raw-cache18/psp167
test ! -e "$cache/PPSSPPSDL"
unsquashfs -cat /mnt/g/Duo-Front-raw-cache18/root-Strip166.squashfs usr/lib/banana/owner-gpu-test/ppsspp/PPSSPPSDL | cmp - p12d/psp/PPSSPPSDL
python3 -B "$here/engine.py" "$work"
mkdir -p "$cache"
cp "$work/PPSSPPSDL" "$cache/"
sha256sum "$cache/PPSSPPSDL"

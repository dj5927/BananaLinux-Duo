#!/bin/bash
set -euo pipefail
export TMPDIR=/dev/shm
here=$(dirname "$(realpath "$0")")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 -B "$here/engine.py" "$work"
cp "$work/PPSSPPSDL" /mnt/g/Duo-Front-raw-cache18/psp168/

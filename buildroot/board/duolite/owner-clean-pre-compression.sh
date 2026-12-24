#!/bin/sh
# Buildroot runs this in its final fakeroot SquashFS copy before mksquashfs.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
python3 "$HERE/owner-clean-stage.py" audit "$1" "${BASE_DIR:?}" "${BR2_CONFIG:?}"
echo 'Owner-clean final pre-compression staging audit passed (not bootable)'

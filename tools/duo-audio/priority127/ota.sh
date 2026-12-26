#!/bin/bash
# Isolate transient OTA data in a private mount namespace.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
test "$(awk '/^MemAvailable:/{print $2}' /proc/meminfo)" -gt 6291456
unshare -m --propagation private bash -ec '
    mount -t tmpfs -o size=5G,nosuid,nodev,noexec,mode=1777 tmpfs /dev/shm
    python3 -Bu "$1" "$PWD" /mnt/g/Duo-Front-raw-cache18 --installed-125
' bash "$here/../../duolite/front-ota/pair124/replay.py"

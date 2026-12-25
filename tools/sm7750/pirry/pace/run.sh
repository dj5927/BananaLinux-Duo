#!/bin/bash
set -eu
case "$2" in alsa|dummy) ;; *) exit 2;; esac
[ -f ./pace ]
root=$(realpath "$1")
echo "5318f0362c29de651d197bce839a47efb393cf06b29e2a837040898498ad7d58  $root/usr/share/banana/sm7750/muted-alsa.conf" | sha256sum --check --status
lib="$root/usr/lib/banana/sm7750-saturn-test"
export QEMU_LD_PREFIX="$root"
timeout 6 qemu-aarch64 -E LD_LIBRARY_PATH="$lib:$root/usr/lib:$root/lib" -E ALSA_CONFIG_PATH="$root/usr/share/banana/sm7750/muted-alsa.conf" -E SDL_AUDIODRIVER="$2" ./pace

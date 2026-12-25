set -eu
H=$(realpath "${SM_HOST:?SM7750 Buildroot host path required}")
SRC=$(realpath "${DOWNLOADS:?Buildroot download directory required}")
test -x "$H/bin/aarch64-linux-gcc"
grep -q "^cpu = 'cortex-a53'" "$H/etc/meson/cross-compilation.conf"
export PATH=$H/bin:$PATH
prefix=$PWD/stage

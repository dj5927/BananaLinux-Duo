set -eu
here=$(realpath "$(dirname "$0")")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
flags="-std=gnu11 -Wall -Wextra -Werror -O2"
gcc $flags -fsanitize=undefined -fno-sanitize-recover=all "$here/test.c" -o "$tmp/native"
"$tmp/native"
"$CC" $flags "$here/test.c" -o "$tmp/arm"
qemu-aarch64 -L "$1" "$tmp/arm"
# Compile the real ioctl/read/poll path as well as the scripted transport.
cat >"$tmp/real.c" <<'SRC'
#include "jack.h"
int start(struct jack *j, int fd) { return jack_start(j,fd); }
int step(struct jack *j) { return jack_step(j); }
SRC
"$CC" $flags -I"$here" -c "$tmp/real.c" -o "$tmp/real.o"

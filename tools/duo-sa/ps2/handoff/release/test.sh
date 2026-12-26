set -eu
tmp=$(mktemp -d)
trap 'rm -f "$tmp/test" "$tmp/test.arm"; rmdir "$tmp"' EXIT
for src in "$@";do
 cmp ps2-release.h "$src/ps2-release.h"
 g++ -std=c++17 -Wall -Werror -I"$src" test-release.cpp -o "$tmp/test"
 "$tmp/test"
 "$CXX" -std=c++17 -static -I"$src" test-release.cpp -o "$tmp/test.arm"
 qemu-aarch64 -cpu cortex-a53 "$tmp/test.arm"
done

set -eu
echo "df6c003f86b6ff994dc71739fe8a0f11c81979fb8eebdf9527b78dc5705ac4ae  $1" | sha256sum -c -
src=$1
cc=$2
root=$3
sed -n '/using OwnerClock=/,/static void OwnerReport(/{ /static void OwnerReport(/!p; }' "$src" > publisher.inc
echo 'static void OwnerReport(OwnerClock::time_point) {}' >> publisher.inc
sed -n '/template<class Slots>/,/^#endif/{ /^#endif/!p; }' "$src" >>publisher.inc
"$cc" -std=c++17 -O2 test-publish.cpp -o test-publish
for args in '' 'oversize' 'no seal';do
 qemu-aarch64 -cpu cortex-a53 -L "$root" ./test-publish $args
done

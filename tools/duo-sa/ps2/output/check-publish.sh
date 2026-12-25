set -eu
echo "9d2d98c60fa3f701f69d2d4d60670126e1b013d699271039e1ff995f0c51265c  $1" | sha256sum -c -
src=$1
cc=$2
root=$3
sed -n '/using OwnerClock=/,/static void OwnerReport(/{ /static void OwnerReport(/!p; }' "$src" > publisher.inc
echo 'static void OwnerReport(OwnerClock::time_point) {}' >> publisher.inc
sed -n '/template<class Slots>/,/^#endif/{ /^#endif/!p; }' "$src" >>publisher.inc
"$cc" -std=c++17 -O2 test-publish.cpp -o test-publish
for mode in 640x360 960x540;do
 for args in '' 'oversize' 'no seal' 'wrong frame size';do
  qemu-aarch64 -cpu cortex-a53 -L "$root" -E BANANA_OWNER_ARMSX2_OUTPUT="$mode" ./test-publish $args
 done
done
qemu-aarch64 -cpu cortex-a53 -L "$root" -E BANANA_OWNER_ARMSX2_OUTPUT=1920x1080 ./test-publish

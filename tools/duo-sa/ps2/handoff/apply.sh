#!/bin/bash
# For an independent, disposable Lite SA45 staging tree only.
set -euo pipefail
patches=$(realpath "$(dirname "$0")")
ui=$(realpath "${1:?supply the Lite UI directory}")
launcher=$(realpath "${2:?supply a disposable extracted Lite root}/usr/libexec/banana")
test "$launcher" != /usr/libexec/banana
check() {
    test -f "$2" && test ! -L "$2" && test "$(sha256sum "$2" | cut -d' ' -f1)" = "$1"
}
check 21de9ba00eb01b6eeaa68a3f7a4ccba02c600099e399eee5e6d6598ad2433e9b "$ui/src/main.cpp"
check a774a6e8d978eddb4bea578fca9b4659de5b530537d5125a87ee1fcc429c615f "$launcher/run-owner-armsx2"
src=$(mktemp "$ui/src/.ps50.XXXXXX")
dst=$(mktemp "$launcher/.ps50.XXXXXX")
trap 'rm -f -- "$src" "$dst"' EXIT
patch --batch -p1 --fuzz=0 -d "$ui" -o "$src" < "$patches/poll.patch"
patch --batch -p1 --fuzz=0 -d "$launcher" -o "$dst" < "$patches/bridge.patch"
check 5138c51b8a829d5c8dd921bc580d32a23d745a92af9d57232d125c19b9bc90b0 "$src"
check c398b8705a188d6f000b842af84a98332a16789e64f8dfc2c75b52d3cf490e4c "$dst"
chmod --reference="$ui/src/main.cpp" "$src"
chmod --reference="$launcher/run-owner-armsx2" "$dst"
mv "$src" "$ui/src/main.cpp"
mv "$dst" "$launcher/run-owner-armsx2"

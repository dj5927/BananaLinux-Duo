set -euo pipefail
here=$(dirname "$0")
r=$(realpath "$1")
dir=/usr/lib/banana/sm7750-easyrpg
sh -n "$r/usr/libexec/banana/run-easyrpg"
python3 -B "$here/test-route.py" "$r" "$2"
qemu-aarch64 -L "$r" -E LD_BIND_NOW=1 -E LD_LIBRARY_PATH="$dir/easyrpg/lib" "$r$dir/easyrpg/easyrpg-player" --version
rc=0
qemu-aarch64 -L "$r" "$r$dir/guard" || rc=$?
test "$rc" = 69
bash "$here/library.sh" "$r" "$3"

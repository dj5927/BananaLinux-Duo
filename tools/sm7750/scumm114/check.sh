set -euo pipefail
v=$(dirname "$0")
root=$1
sh -n "$root/usr/libexec/banana/run-scummvm"
python3 -B "$v/test-launch.py" "$root"
python3 -B "$v/test-route.py" "$root" "$2"
qemu-aarch64 -L "$root" -E LD_LIBRARY_PATH=/usr/lib/banana/sm7750-saturn-test "$root/usr/bin/scummvm" --version
bash "$v/library.sh" "$root" "$3"

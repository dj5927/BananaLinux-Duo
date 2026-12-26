set -eu
v=$(realpath "$(dirname "$0")")
prev=$v/../dc115
lib=$1/usr/libexec/banana
cmp "$lib/run-flycast" "$v/worker.py"
cmp "$lib/sm7750/dc/worker.py" "$v/worker.py"
cmp "$lib/sm7750/dc/guest" "$prev/run-flycast"
sh -n "$lib/sm7750/dc/guest"
PYTHONHOME="$1/usr" qemu-aarch64 -L "$1" "$1/usr/bin/python3.14" -B -c 'import runpy,sys; w=runpy.run_path(sys.argv[1]); assert w["MODELS"]==("retroid-duo","retroid-duo-lite-plus"); print("PASS ARM64 worker imports")' "$lib/run-flycast"
python3 -B "$prev/test-route.py" "$1" "$2"
bash "$prev/test-entry.sh" "$1"
bash "$prev/library.sh" "$1" "$3"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
PYTHONHOME="$1/usr" qemu-aarch64 -L "$1" "$1/usr/bin/python3.14" -B "$prev/test-profile.py" "$1" "$t"

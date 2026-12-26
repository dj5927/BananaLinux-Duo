set -eu
v=$(dirname "$0")
sh -n "$1/usr/libexec/banana/run-flycast"
python3 -B "$v/test-route.py" "$1" "$2"
bash "$v/test-entry.sh" "$1"
bash "$v/library.sh" "$1" "$3"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
PYTHONHOME="$1/usr" qemu-aarch64 -L "$1" "$1/usr/bin/python3.14" -B "$v/test-profile.py" "$1" "$t"

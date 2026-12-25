#!/bin/bash
# Inputs are trusted local prototype SquashFS files only.
set -euo pipefail
ulimit -c 0
src=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d "$PWD/view-test.XXXXXXXX")
trap 'rm -f -- "$tmp/fixture" "$tmp/test" "$tmp/args"; rmdir -- "$tmp"' EXIT
case ${3:-mount} in
    mount) test_source=test-mount-view.c ;;
    fallback) test_source=test-fallback.c ;;
    *) echo "Use mount or fallback" >&2; exit 2 ;;
esac
gcc -Wall -Wextra -Werror -O2 "$src/$test_source" -lcrypto -o "$tmp/test"
python3 - "$tmp/fixture" "$1" "$2" > "$tmp/args" <<'PY'
import hashlib, shutil, stat, sys
from pathlib import Path
out = Path(sys.argv[1])
with out.open('xb') as f:
    f.truncate(2<<30)
    pins = []
    for i, path in enumerate(map(Path, sys.argv[2:])):
        st = path.lstat()
        if not stat.S_ISREG(st.st_mode) or not 0 < st.st_size <= 1<<30:
            raise ValueError('expected bounded regular input')
        with path.open('rb') as src:
            pins.append(hashlib.file_digest(src,'sha256').hexdigest())
            print(st.st_size, pins[-1])
            src.seek(0)
            f.seek(i<<30)
            shutil.copyfileobj(src,f,1<<20)
    if pins[0] == pins[1]:
        raise ValueError('need distinct inputs')
out.chmod(0o400)
PY
read -r -a args <<< "$(tr '\n' ' ' < "$tmp/args")"
"$tmp/test" "$tmp/fixture" "${args[@]}"
for attempt in {1..20}; do
    remaining=$(losetup -j "$tmp/fixture")
    if [[ -z "$remaining" ]]; then echo "PASS fixture detached"; exit 0; fi
    sleep 0.1
done
echo "Fixture still referenced" >&2
exit 1

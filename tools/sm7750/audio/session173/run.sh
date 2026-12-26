#!/bin/bash
set -euo pipefail
export TMPDIR=/dev/shm
export stage173=$(dirname "$(realpath "$0")")
export server=$(realpath "$stage173/../server154")
export sandbox173=$(mktemp -d)
trap 'rm -rf "$sandbox173"' EXIT
sed -e 's|^base=Path(__file__).*|base=Path(os.environ["server"]).parent\nsys.path[:0]=[os.environ["server"],os.environ["stage173"]]|' \
    -e '/^        with patch.object(sp,.*track):/r '"$stage173/integrated.inc" \
    -e '/^        with patch.object(sp,.*track):/,+1d' "$server/test.py" >"$sandbox173/run.py"
sed -e 's|^here=.*|here=$server|;s|sm146/|sm169/|g;s|"$here/test.py"|"$sandbox173/run.py"|' "$server/check.sh" >"$sandbox173/check.sh"
unshare -m --propagation private bash "$sandbox173/check.sh"

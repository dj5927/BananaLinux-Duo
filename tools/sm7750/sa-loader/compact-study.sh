#!/bin/bash
# Trusted disposable offline inputs only. No mount, block device or boot entry.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
root=$(realpath -e "$1")
dest=$(realpath -m "$2")
prefix=$3
[[ "$root" != / && "$dest/" != "$root/"* && ! -e "$dest" ]]
python3 -B "$here/check-readback.py" "$root"
mkdir "$dest"
cd "$dest"
python3 -B "$here/slim.py" "$root/lib/modules" stripped "${prefix}strip" "${prefix}objdump"
python3 -B "$here/preload-pins.py" "$root" pinned.json
cp -al "$root" compact
python3 - <<'PY'
from pathlib import Path
import os
import json
pinned=set(json.loads(Path("pinned.json").read_text()))
for module in Path('stripped').rglob('*.ko'):
    if str(module.relative_to("stripped")) in pinned:
        continue
    target = Path('compact/lib/modules')/module.relative_to('stripped')
    a, b = module.stat(), target.lstat()
    if (a.st_mode, a.st_uid, a.st_gid) != (b.st_mode, b.st_uid, b.st_gid):
        raise ValueError('unexpected module metadata')
    os.replace(module, target)
PY
python3 -B "$here/preload-pins.py" compact
mkdir indices
depmod -b "$PWD/compact" -o "$PWD/indices" 7.2.6
for name in modules.dep modules.alias modules.softdep modules.symbols; do
    cmp "compact/lib/modules/7.2.6/$name" "indices/lib/modules/7.2.6/$name"
done
mksquashfs compact compact.sqfs -noappend -no-progress -processors 4 -all-time 0 -mkfs-time 0 -comp gzip -no-exports
unsquashfs -processors 3 -no-progress -d readback compact.sqfs
python3 -B "$here/check-readback.py" readback
python3 -B "$here/preload-pins.py" readback
python3 - <<'PY'
from pathlib import Path
import filecmp
a, b = Path('compact'), Path('readback')
for f in a.rglob('*'):
    g = b/f.relative_to(a)
    x, y = f.lstat(), g.lstat()
    if (x.st_mode, x.st_uid, x.st_gid) != (y.st_mode, y.st_uid, y.st_gid):
        raise ValueError('readback metadata mismatch '+str(f))
    if f.is_symlink():
        if f.readlink() != g.readlink():
            raise ValueError('symlink mismatch '+str(f))
    elif f.is_file() and not filecmp.cmp(f, g, shallow=False):
        raise ValueError('readback mismatch '+str(f))
print('PASS readback bytes, owners and modes')
PY

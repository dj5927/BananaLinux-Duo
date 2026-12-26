#!/bin/bash
# Use in a private namespace after the compressed root was finalized.
set -euo pipefail
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
r=$(mktemp -d)
mount -t squashfs -o loop,ro,nodev,nosuid "$cache/root-Pad121.squashfs" "$r"
trap 'umount "$r";rmdir "$r"' EXIT
cmp ../pad121/banana-ui "$r/usr/bin/banana-ui"
cmp ../audio79/v1/libSDL3.so.0 "$r/usr/lib/banana/owner-gpu-test/libSDL3.so.0"
cmp ../audio79/plugin/libasound_module_pcm_pipewire.so "$r/usr/lib/alsa-lib/libasound_module_pcm_pipewire.so"
cmp ../pcm107/trial/keep/front.conf "$r/usr/share/pipewire/front.conf"
python3 -B - "$r" "$cache" <<'PY'
import hashlib,json,sys
from pathlib import Path
root,cache=map(Path,sys.argv[1:])
etc=root/'etc/banana'
data=json.loads((etc/'private-ota-identity.json').read_bytes())
if data['release']!='0.8.0.121-beta7' or data['board']!='duolite':
    raise ValueError('identity mismatch')
for name in ('version','release'):
    if (etc/name).read_text()!=data['release']+'\n':
        raise ValueError('stale '+name)
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
if sha(Path('source.json'))!=data['source_receipt_sha256']:
    raise ValueError('stale receipt')
old,new=(json.loads(Path(f'../lite{i}/source.json').read_bytes())['delta'] for i in (113,121))
diff={key for key in old.keys() | new.keys() if old.get(key)!=new.get(key)}
if diff!={'usr/bin/banana-ui','etc/banana/version','etc/banana/release'}:
    raise ValueError(diff)
for key in diff:
    if sha(root/key)!=new[key]:
        raise ValueError(key)
for lang in ('ko','en'):
    ref,now=[cache/(name+'-menu-'+lang) for name in ('Sat113','Pad121')]
    names={p.name for p in ref.glob('*.png')}
    if len(names)!=35 or names!={p.name for p in now.glob('*.png')}:
        raise ValueError('missing dashboard')
    for name in names | {'data/rpg-per-game.conf'}:
        if sha(ref/name)!=sha(now/name):
            raise ValueError(name)
print('PASS 70 production dashboard images, 2 per-game configs, version and receipt')
PY
PYTHONHOME="$r/usr" qemu-aarch64 -L "$r" "$r/usr/bin/python3.14" -B ../horizontal59/readback.py "$r" "$cache"/Release89-{hat,button,stick}-{ko,en} ../horizontal59/{hat,button,stick}/retroid*
echo POST121-PASS

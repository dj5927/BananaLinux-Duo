#!/bin/bash
# Run under unshare -m as root, with the private A image and patched UI source.
set -euo pipefail
base=$(mktemp -d /dev/shm/front-psp.XXXXXX)
chmod 755 "$base"
r=$base/root
mkdir "$r"
mount -t squashfs -o ro,nodev,nosuid,loop "$1" "$r"
trap 'umount "$r"; rm -rf "$base"' EXIT
g++ -std=c++17 -I"$2" -x c++ - -o "$base/status" <<'CPP'
#include "sa-owner-controls.h"
#include <cassert>
int main(int argc,char**argv) {
    using namespace banana::owner_sa;
    assert(argc==2);
    Status result;
    assert(readStatus(argv[1],result,1000));
    assert(result.detail=="PPSSPP");
    assert(admitted("psp",result.phase,result.caps)==(Exit|Menu));
    assert(admitted("psp","failed",result.caps)==Exit);
    assert(!readStatus(argv[1],result,0));
}
CPP
mkdir "$base/run"; chown 1000:1000 "$base/run"
setpriv --reuid 1000 --regid 1000 --clear-groups env PYTHONHOME="$r/usr" qemu-aarch64 -L "$r" "$r/usr/bin/python3.14" -B - "$r" "$base/run" <<'PY'
import os,sys
from pathlib import Path
root,tmp=map(Path,sys.argv[1:])
assert os.getuid()==os.getgid()==1000
sys.path.insert(0,str(root/'usr/libexec/banana/sm7750/psp'))
import supervisor, lite_status, lite_profile, channel99
assert os.access(root/'usr/libexec/banana/run-psp',os.X_OK)
assert supervisor.exact(root/'etc/banana/sm7750-psp-owner-test',b'sm7750-psp-owner-test-v1\n')
assert len(supervisor.verify_components(root/'usr/lib/banana/sm7750-psp-test')['files'])==194
lite_status.Path=lambda p: tmp if p=='/run/banana' else Path(p)
dest=tmp/f'mkxp-status-{os.getpid()}'
os.environ['BANANA_EASY_STATUS_FILE']=str(dest)
assert lite_status.report('PPSSPP','quit,menu')
dest.rename(tmp/'status')
PY
"$base/status" "$base/run/status"
echo 'PASS UID 1000 PSP manifest and ARM status to frontend capability parser'

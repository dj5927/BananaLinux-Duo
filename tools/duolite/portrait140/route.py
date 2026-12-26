"""Execute the two private routing fragments with live inherited FDs, no DRM."""
from pathlib import Path
import os,sys,subprocess,tempfile
root=Path(sys.argv[1]).resolve()
lib=root/"usr/libexec/banana"
hardware=(lib/"duolite-launch-hardware").read_text()
hardware=hardware.replace('/etc/banana/',str(root/'etc/banana')+'/')
wrapper=(lib/"run-retroarch").read_text()
entry=wrapper[wrapper.index("    if duo_bf_owner_test_core"):wrapper.index('    if [ "$BF_OWNER_TEST" = 0 ] &&')]
start=wrapper.index("            elif [ \"$BF_OWNER_TEST\" != 1 ] && ! duo_nonprivate_core")
gate=wrapper[start:wrapper.index("            elif ! duo_top_lease",start)]
bf=(lib/"run-bananafront").read_text()
body=bf[bf.index('    [ "${BANANA_DUO_BF_APPROVED'):bf.index("\nfi\n# Per-system defaults")]
with tempfile.TemporaryDirectory() as d:
    fifo=Path(d)/'fifo'
    os.mkfifo(fifo)
    os.dup2(os.open('/dev/null',os.O_RDONLY),10)
    os.dup2(os.memfd_create('queue'),12)
    cmd=hardware+"""
set -eu
duo_bf_owner_test_core() { echo marker; test "$1" = fbneo && test "$valid" = 1; }
duo_top_lease() { test "$lease" = 1; }
BF_OWNER_TEST=0
CORE=/usr/lib/libretro/fbneo_libretro.so
BF=/usr/bin/bananafront
BANANA_SYSTEM=fbneo
BANANA_DRM_LEASE_FD=10
BANANA_FBNEO_DUAL_FD=12
BANANA_FBNEO_DUAL_GENERATION=1
""" +entry+"\nif false;then :\n"+gate+"""
    exit 69
fi
(duo_fbneo_transport_clear; test -z "${BANANA_FBNEO_DUAL_FD:-}")
BF_OWNER_TEST=0
""" +body+"""
test -e /proc/self/fd/10
test -e /proc/self/fd/12
test "$BANANA_FBNEO_DUAL_FD" = 12
test "$BF_OWNER_TEST" = 1
echo admitted
"""
    for valid,lease,host,approved in [(1,1,1,1),(0,1,1,1),(1,0,1,1),(1,1,0,1),(1,1,1,0)]:
        env=dict(os.environ,valid=str(valid),lease=str(lease),DUO_REQ=str(host),
                 BANANA_DUO_MENU_HOST=str(host),BANANA_DUO_BF_APPROVED="1",
                 BANANA_DUO_BF_OWNER_TEST_APPROVED=str(approved),BANANA_RA_OUT=str(fifo))
        p=subprocess.run(["qemu-aarch64","-L",root,root/"bin/busybox","sh","-c",cmd],
                         pass_fds=(10,12),env=env,capture_output=True,text=True)
        if valid and lease and host and approved:
            assert p.returncode==0 and p.stdout.splitlines()==["marker","marker","admitted"],p.stderr+p.stdout
        else:
            assert p.returncode==69 and "admitted" not in p.stdout,(p.returncode,p.stderr,p.stdout)
    print("PASS BusyBox inherited queue, two marker calls, four unavailable routes")

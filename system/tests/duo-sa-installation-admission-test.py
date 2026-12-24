#!/usr/bin/env python3
"""Actual shared launchers: rejected Retroid donor paths, no ROM or /data effects."""
from pathlib import Path
import os, subprocess, sys, tempfile
S=Path(__file__).resolve().parents[1]/"rootfs/usr/libexec/banana"
with tempfile.TemporaryDirectory() as work:
    root=Path(work); board=root/"etc/banana/board"
    board.parent.mkdir(parents=True)
    marker=root/"donor-ran"
    donor=root/"data/store/apps/gbads/launch.sh"
    donor.parent.mkdir(parents=True)
    donor.write_text("#!/bin/sh\ntouch '"+str(marker)+"'\n")
    donor.chmod(0o755)
    oldstate=root/"data/states/nds/test.resume.mst";oldstate.parent.mkdir(parents=True);oldstate.write_bytes(b"retain-old-state")
    def call(name,args):
        src=(S/name).read_text()
        # Remap all absolute device/user-data prefixes to a disposable tree.
        for prefix in ("/etc/banana/","/data/","/usr/lib/banana/","/usr/libexec/banana/","/usr/share/banana/","/usr/bin/","/run/banana/"):
            src=src.replace(prefix,str(root)+prefix)
        f=root/name;f.write_text(src)
        cmd=[sys.executable if name=="run-gbads" else "/bin/sh",str(f),*args]
        return subprocess.run(cmd,capture_output=True,text=True,env={**os.environ,"BANANA_BOARD":"rgds","BANANA_NDS_NATIVE_LEASE":"1","BANANA_DRM_LEASE_FD":"99"})
    for model in ("duolite","duolite-plus","duo"):
        board.write_text(model+"\n")
        for name,args in (("run-gbads",[str(donor)]),("run-duckstation",["test.chd"]),("run-kyuhachi",["test.hdi"]),
                          ("run-nds",["test.nds"]),("run-bananads",["test.nds"]),("run-rpg",["easyrpg","test.ldb"])):
            r=call(name,args)
            assert r.returncode!=0,(model,name,r)
            assert ("qualified" in r.stderr or "pilot" in r.stderr),(model,name,r.stderr)
            assert not marker.exists() and oldstate.read_bytes()==b"retain-old-state",(model,name)
    # The exact existing RGDS Store fallback survives: the fixture donor
    # executes only for RGDS/Plus and never touches real data.
    for model in ("rgds","rgds-plus"):
        board.write_text(model+"\n")
        r=call("run-gbads",[str(donor)])
        assert r.returncode==0 and marker.is_file(),(model,r)
        marker.unlink()
print("PASS 18 Retroid launch denials, RGDS/Plus donor wrapper intact; existing state retained")

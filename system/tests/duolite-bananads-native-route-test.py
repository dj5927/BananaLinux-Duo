#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""ROM-free stock launch-resolver fixture; no /data writes or host emulator."""
import os
from pathlib import Path
import subprocess
import tempfile
ROOT = Path(__file__).resolve().parents[1]/"rootfs/usr/libexec/banana"
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    conf=root/"config"; conf.mkdir()
    launch=root/"launch"; launch.mkdir()
    for exe in ("run-bananads","run-drastic","run-nanods"):
        p=launch/exe
        p.write_text("#!/bin/sh\nprintf '%s:%s\\n' '"+exe+"' \"$1\"\n")
        p.chmod(0o755)
    rom=root/"한글 게임.nds"; rom.write_bytes(bytes(32))
    env=dict(os.environ,BANANA_NDS_CONFIG_DIR=str(conf),BANANA_NDS_LAUNCHERS=str(launch),
             BANANA_NANODS_BIN=str(launch/"run-nanods"))
    env.pop("BANANA_NDS_NATIVE_LEASE",None)
    def run(want, owner, game=rom):
        (conf/"settings.conf").write_text("nds_emulator = "+want+"\n")
        e=dict(env)
        if owner:e["BANANA_NDS_NATIVE_LEASE"]="1"
        return subprocess.run(["sh",ROOT/"run-nds",str(game)],env=e,capture_output=True,text=True)
    assert "run-bananads:" in run("bananads",True).stdout
    assert run("superdrastic",True).returncode!=0
    assert run("nanods",True).returncode!=0
    assert "run-drastic:" in run("superdrastic",False).stdout
    assert "run-nanods:" in run("nanods",False).stdout
    (conf/"nds-per-game.conf").write_text(rom.name+" = superdrastic\n")
    assert run("bananads",True).returncode!=0
    assert "run-drastic:" in run("bananads",False).stdout
    # DSi remains BananaDS as in the stock resolver.
    dsi=root/"Synthetic.dsi"; dsi.write_bytes(b"")
    assert "run-bananads:" in run("superdrastic",True,dsi).stdout
    # Actual owner-test branch, with explicit board/marker and mocked native
    # lease/save-lock fixture; no actual device, game or save write.
    fake=root/"fixture";(fake/"etc/banana").mkdir(parents=True)
    (fake/"etc/banana/board").write_text("duolite\n")
    (fake/"etc/banana/duolite-owner-sa-test").write_text("private test fixture")
    marker=fake/"usr/share/banana/duolite";marker.mkdir(parents=True)
    (marker/"bananads-native-pilot").write_text("bananads-native-dual-lease:pilot-v1\n")
    helper=fake/"usr/libexec/banana";helper.mkdir(parents=True)
    (helper/"duolite-launch-hardware").write_text('duo_owner_sa_test(){ [ "$TEST_OWNER" = yes ]; }\n')
    src=(ROOT/"run-nds").read_text()
    for prefix in ("/etc/banana/","/usr/share/banana/","/usr/libexec/banana/"):
        src=src.replace(prefix,str(fake)+prefix)
    wrapper=root/"test-route";wrapper.write_text(src)
    bindir=root/"bin";bindir.mkdir()
    lock=bindir/"python3";lock.write_text("#!/bin/sh\nexit 0\n");lock.chmod(0o755)
    def owner_test(game=rom,**changes):
        e={**env,"PATH":str(bindir)+":"+env["PATH"],"BANANA_NDS_NATIVE_LEASE":"1",
           "BANANA_DRM_LEASE_FD":"9","BANANA_NDS_LOCK_FD":"8","TEST_OWNER":"yes",
           "BANANA_DUO_NDS_TEST_SESSION":"duolite-bananads-owner-test-v1",**changes}
        return subprocess.run(["sh",str(wrapper),str(game)],env=e,capture_output=True,text=True)
    assert "run-bananads:" in owner_test().stdout
    assert owner_test(TEST_OWNER="no").returncode!=0
    assert owner_test(BANANA_DUO_NDS_TEST_SESSION="").returncode!=0
    assert owner_test(BANANA_DRM_LEASE_FD="2").returncode!=0
    assert owner_test(dsi).returncode!=0
print("PASS actual run-nds route: stock/pilot and explicit private test identity, stale override and DSi refusal")

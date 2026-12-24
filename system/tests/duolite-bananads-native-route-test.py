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
print("PASS actual run-nds route: only BananaDS in dual native pilot, existing RGDS and DSi resolver intact")

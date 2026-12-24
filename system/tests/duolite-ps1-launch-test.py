#!/usr/bin/env python3
"""Execute the real launch selection, replacing only immutable fixture path roots."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

SRC=Path(__file__).resolve().parents[1]/"rootfs/usr/libexec/banana"
with tempfile.TemporaryDirectory(prefix="ps1-launch-") as tmp:
    d=Path(tmp)
    for p in ("data/banana","data/roms/psx","etc/banana","usr/lib/libretro","usr/libexec/banana",
              "sys/class/drm","data/retroarch/config"):
        (d/p).mkdir(parents=True,exist_ok=True)
    lib=d/"usr/libexec/banana"
    trace=d/"trace"
    rom=d/"data/roms/psx/한글 폴더/게임 (한글) [CD 1] '판.cue";rom.parent.mkdir();rom.write_bytes(b"fixture")
    (d/"etc/banana/board").write_text("duolite\n")
    (d/"etc/banana/settings.conf").write_text("core.psx = duckstation_sa\n")
    for name in ("pcsx_rearmed","swanstation"):
        (d/"usr/lib/libretro"/(name+"_libretro.so")).write_bytes(b"synthetic not executable")
    def rewrite(source):
        for old in ("/usr/libexec/banana","/etc/banana","/usr/lib/libretro","/usr/lib/banana","/sys/class/drm","/data"):
            source=source.replace(old,str(d)+old)
        return source.replace("/usr/bin/python3",sys.executable)
    launcher=lib/"run-ps1"; launcher.write_text(rewrite((SRC/"run-ps1").read_text()));launcher.chmod(0o755)
    helper=lib/"ps1-lite-storage.py";helper.write_text(rewrite((SRC/"ps1-lite-storage.py").read_text()))
    defaults=lib/"emulator-defaults";defaults.write_text("emu_override(){ :; }\n")
    ra=lib/"run-retroarch";ra.write_text('#!/bin/sh\nprintf "%s|%s|%s|%s\\n" "$1" "$BANANA_SYSTEM" "$BANANA_GAME_CORE" "$2" > "$TRACE"\n');ra.chmod(0o755)
    def run(selected,expected):
        trace.unlink(missing_ok=True)
        env={**os.environ,"TRACE":str(trace),"BANANA_GAME_CORE":selected,"BANANA_SYSTEM":""}
        ret=subprocess.run([launcher,rom],env=env,capture_output=True,text=True)
        assert ret.returncode==expected,(selected,ret.stderr)
        return trace.read_text() if trace.exists() else ""
    assert run("",0)==f"pcsx_rearmed|psx|pcsx_rearmed|{rom}\n"
    assert run("swanstation",69)==""
    (d/"etc/banana/swanstation-qualified").write_text("631f0fb31b809e0f889d7c551fe695788e39c1d3\n")
    assert run("swanstation",0)==f"swanstation|psx|swanstation|{rom}\n"
    assert run("duckstation_sa",69)==""
    (d/"usr/lib/libretro/swanstation_libretro.so").unlink()
    assert run("swanstation",69)==""
    assert (d/"etc/banana/settings.conf").read_text()=="core.psx = duckstation_sa\n"
    print("PASS real Lite PS1 launch entry: basic default, qualified Swan, missing/foreign core rejected and no RG DS default override")

    # Execute the actual recovery function, not a reimplemented equivalent.
    runner=(SRC/"run-retroarch").read_text()
    restore=runner[runner.index("restore_system_defaults() {"):runner.index("\nrestore_system_defaults\n")]
    scope=runner[runner.index("scoped() {"):runner.index("\n# All newly shipped Lite")]
    cfg=d/"journal-config"
    old='savefile_directory = "/data/saves"\nsavestate_directory = "/data/states"\nblock_sram_overwrite = "false"\n'
    cfg.write_text(old)
    command=("set -eu\nCFG="+str(cfg)+"\nSKEEP="+str(d/"keep")+"\nSKEYS="+str(d/"keys")
             +"\nSCFG="+str(d/"extra")+"\n"+restore+"\n"+scope
             +"\nscoped savefile_directory /data/saves/psx\nscoped savestate_directory /data/states/psx/swanstation"
              "\nscoped block_sram_overwrite true\ncp \"$SCFG\" \"$CFG\"\nrestore_system_defaults\n")
    subprocess.run(["sh","-c",command],check=True)
    assert set(cfg.read_text().splitlines())==set(old.splitlines())
    print("PASS actual shared launcher journal restores PS1 keys after simulated power interruption")

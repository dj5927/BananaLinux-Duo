#!/usr/bin/env python3
"""Real registry merger + additive folder creation on first boot and upgrade."""
import importlib.util
from pathlib import Path
import subprocess
import tempfile

LIB=Path(__file__).resolve().parents[1]/"rootfs/usr/libexec/banana"
spec=importlib.util.spec_from_file_location("layout",LIB/"rom-folder-layout.py")
layout=importlib.util.module_from_spec(spec);spec.loader.exec_module(layout)
with tempfile.TemporaryDirectory(prefix="rom-folder-upgrade-") as tmp:
    root=Path(tmp);data=root/"data";data.mkdir()
    img=root/"systems.conf";card=root/"card.conf";merged=root/"merged.conf"
    hist=root/"systems.history";hist.write_text("")
    denied=root/"systems.withheld";denied.write_text("psx\n")
    img.write_text("[gba]\nrun = run-gba %ROM%\n[files]\nfolder = /usr/share/apps\nrun = virtual\n")
    card.write_text("[gba]\nfolder = My_GBA-ROMs\nrun = run-gba %ROM%\n[psx]\nrun = old-private\n[custom]\nfolder = Custom_System/my-roms\nrun = command\n[escape]\nfolder = ../escape\nrun = command\n")
    previous=card.read_bytes()
    def boot():
        subprocess.run([LIB/"systems-merge",img,card,merged,hist,denied],check=True)
        return layout.layout(data,img.read_text(),merged.read_text())
    assert boot()==[]
    roms=data/"roms"
    assert all((roms/x).is_dir() for x in ("gba","My_GBA-ROMs","Custom_System/my-roms"))
    assert not (roms/"psx").exists() and not (data/"escape").exists() and not (roms/"files").exists()
    user=roms/"My_GBA-ROMs/user.gba";user.write_bytes(b"original user game")
    (roms/"conflict").write_bytes(b"keep this")
    outside=root/"outside";outside.mkdir()
    (roms/"link").symlink_to(outside)
    # A new immutable candidate adds systems and paths on an existing card
    # whose old stock overrides still exist. No user files move or vanish.
    img.write_text(img.read_text()+"[psx]\nrun = run-ps1 %ROM%\n[ngp]\nrun = run-ra mednafen_ngp %ROM%\n"
                   "[wonderswan]\nrun = run-ra mednafen_wswan %ROM%\n[new-id]\nfolder = conflict\nrun = command\n"
                   "[new-link]\nfolder = link/subdir\nrun = command\n")
    denied.write_text("")
    assert sorted(boot())==["conflict","link/subdir"]
    assert all((roms/x).is_dir() for x in ("psx","ngp","wonderswan","gba"))
    assert user.read_bytes()==b"original user game" and card.read_bytes()==previous
    assert not list(outside.iterdir()) and (roms/"conflict").read_bytes()==b"keep this"
    assert sorted(boot())==["conflict","link/subdir"]
    print("PASS first boot and upgraded stock/custom system folders; withheld/absolute/traversal/symlink/file safe; user bytes intact")
    bios=data/"bios"
    assert not bios.exists()
    img.write_text(img.read_text()+"[ps2]\nrun = run-ps2 %ROM%\n[saturn]\nrun = run-saturn %ROM%\n")
    conflicts=["conflict","link/subdir"]
    assert sorted(boot())==conflicts
    for name in ("saturn","ps2"):
        assert (roms/name).is_dir()
        (bios/name/"한글 test.bin").write_bytes(b"user")
    assert sorted(boot())==conflicts
    for name in ("saturn","ps2"):
        assert (bios/name/"한글 test.bin").read_bytes()==b"user"
        (bios/name).rename(bios/(name+".old"))
    (bios/"ps2").write_bytes(b"keep")
    (bios/"saturn").symlink_to(outside)
    assert sorted(boot())==sorted(conflicts+["bios/ps2","bios/saturn"])
    assert not list(outside.iterdir()) and (bios/"ps2").read_bytes()==b"keep"
    print("PASS PS2 and Saturn BIOS folders on upgrade, repeat, file and symlink conflicts")

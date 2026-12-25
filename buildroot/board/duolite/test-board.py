#!/usr/bin/env python3
"""Regular-file fixtures for the SD-only mechanical admission and image layout."""
import gzip
import ast
import importlib.util
import struct
import os
import stat
import shutil
import json
from pathlib import Path
import subprocess
import tempfile

b = Path(__file__).resolve().parent

def exec_ok(*a, **kw):
    return subprocess.run(a, check=True, capture_output=True, text=True, **kw)

def test_overlay_executables():
    # Match the actual staged-root validator before a cold firmware build.
    # Buildroot copies overlay attributes, so a 0644 checked-in shell helper
    # will fail after package compilation even if its shell unit tests pass.
    tree = ast.parse((b / "check-board-root.py").read_text())
    entries = [ast.literal_eval(n.value) for n in tree.body
               if isinstance(n, ast.Assign) and any(
                   isinstance(t, ast.Name) and t.id == "required_exec" for t in n.targets)]
    assert len(entries) == 1 and entries[0]
    overlays = (b / "rootfs", b.parents[2] / "system/rootfs")
    feed = "usr/libexec/banana/duolite-ota-feed"
    manifest = b.parents[2] / "tools/duolite/public-source-omissions.json"
    if manifest.exists():
        assert all(not os.path.lexists(overlay / feed) for overlay in overlays)
    else:
        entries[0] += (feed,)
    for name in entries[0]:
        source = next((overlay / name for overlay in overlays
                       if os.path.lexists(overlay / name)), None)
        assert source is not None and source.is_file() and not source.is_symlink(), name
        assert source.stat().st_mode & stat.S_IXUSR, f"overlay executable mode missing: {source}"
    print("Overlay executable inventory: all required staged-root shell helpers executable")

def test_public_owner_clean_ota_feed():
    # Exercise the actual complete validator in isolated regular-file roots.
    # Public omission is exact; a private owner-clean and ordinary root
    # still require the original executable and all their existing checks.
    validator = b / "check-board-root.py"
    tree = ast.parse(validator.read_text())
    def literal(name):
        return next(ast.literal_eval(n.value) for n in tree.body
                    if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in n.targets))
    feed = literal("private_feed")
    repo = b.parents[2]
    with tempfile.TemporaryDirectory(prefix="duolite-ota-omission-") as temp:
        t = Path(temp); staging = t / "target"
        fixture_repo = t / "source"; fixture_board = fixture_repo / "buildroot/board/duolite"
        fixture_board.mkdir(parents=True)
        shutil.copy2(validator, fixture_board / validator.name)
        shutil.copy2(b / "owner-clean-stage.py", fixture_board / "owner-clean-stage.py")
        tools = fixture_repo / "tools/duolite"; tools.mkdir(parents=True)
        policy = repo / "tools/duolite/owner-alpha6-firmware-policy.json"
        shutil.copy2(policy, tools / policy.name)
        manifest = tools / "public-source-omissions.json"
        actual_manifest = repo / "tools/duolite/public-source-omissions.json"
        if actual_manifest.exists():
            manifest_data = actual_manifest.read_bytes()
        else:
            manifest_data = json.dumps({"schema":"duolite-public-source-omissions-v1","omitted":[
                {"path":"system/rootfs/"+feed},{"path":"buildroot/board/duolite/rootfs/"+feed}]}).encode()
        manifest.write_bytes(manifest_data)
        def put(rel, data=b"fixture", executable=False):
            p = staging / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data)
            p.chmod(0o755 if executable else 0o644); return p
        put("etc/banana/board", b"duolite\n")
        put("etc/banana/update-family", b"duolite-rgds-v1\n")
        marker = put("etc/banana/owner-root-incomplete", b"duolite-owner-clean-root-not-bootable-v1\n")
        for name in literal("required_exec"): put(name, executable=True)
        for name in literal("required_paths"): put(name)
        for entry in json.loads(policy.read_bytes())["firmware"]:
            (staging / entry["path"]).parent.mkdir(parents=True, exist_ok=True)
        for rel, dest in (("var/lib/alsa","/run/banana/alsa"),("var/lib/tqftpserv","/run/banana/tqftpserv"),
                          ("var/lib/bluetooth","/run/banana/bluetooth"),("var/lib/bluealsa","/run/banana/bluealsa"),
                          ("etc/resolv.conf","../run/resolv.conf")):
            p=staging/rel;p.parent.mkdir(parents=True,exist_ok=True);p.symlink_to(dest)
        def check(owner, error=None):
            args=["python3","-B",str(fixture_board/validator.name),str(staging)]
            if owner:args.append("--owner-clean")
            p=subprocess.run(args,capture_output=True,text=True)
            assert (p.returncode==0) == (error is None),p.stdout+p.stderr
            if error is not None:assert error in p.stderr,p.stderr
        check(True)
        for wrapper in ("usr/libexec/banana/run-retroarch", "usr/libexec/banana/run-bananafront"):
            (staging / wrapper).chmod(0o644)
            check(True, "missing executable: " + wrapper)
            (staging / wrapper).chmod(0o755)
        check(True)
        p=put(feed,executable=True);check(True,"private OTA feed forbidden");p.unlink()
        p.symlink_to("/nonexistent");check(True,"private OTA feed forbidden");p.unlink()
        source_feed=fixture_repo/"system/rootfs"/feed;source_feed.parent.mkdir(parents=True);source_feed.write_bytes(b"fixture")
        check(True,"private OTA feed present in public source overlay");source_feed.unlink()
        manifest.write_text('{"schema":"duolite-public-source-omissions-v1","omitted":[]}')
        check(True,"missing exact OTA feed omission record");manifest.write_bytes(manifest_data)
        enabled=put("etc/banana/update-enabled");check(True,"development image must not enable OTA");enabled.unlink()
        # Private owner-clean retains acceptance only with its real helper.
        manifest.unlink();check(True,"missing executable: "+feed)
        p=put(feed,executable=True);check(True)
        # Ordinary profile still requires executable AND firmware, no owner marker.
        marker.unlink()
        for name in literal("firmware_paths"):put(name)
        p.unlink();check(False,"missing executable: "+feed)
        p=put(feed,executable=True);check(False)
        (staging/literal("firmware_paths")[0]).unlink();check(False,"missing board component")
    print("Public OTA omission and launcher-mode guards: 4 accepted and 9 refused root fixtures")

def test_gate():
    with tempfile.TemporaryDirectory(prefix="duolite-sd-") as temp:
        t = Path(temp)
        sys = t / "sys"
        block = sys / "class/block"
        hw = sys / "firmware/devicetree/base"
        hw.mkdir(parents=True)
        proc = t / "proc/self"
        proc.mkdir(parents=True)
        script = t / "read-only-sd-profile"
        body = (b / "rootfs/usr/libexec/banana/duolite-sd-profile").read_text()
        script.write_text(body.replace("/sys/", str(sys) + "/").replace("/proc/", str(t / "proc") + "/"))
        card = block / "mmcblk0"
        (card / "device").mkdir(parents=True)
        p = block / "mmcblk0p1"
        for n, label in ((1, "boot"), (2, "banana-root-a"), (3, "banana-root-b")):
            part = block / f"mmcblk0p{n}"
            part.mkdir()
            (part / "uevent").write_text(f"PARTNAME={label}\n")
            (part / "size").write_text("524288\n" if n == 1 else "2097152\n")
        (p / "start").write_text("32768\n")
        dev = sys / "dev/block"
        dev.mkdir(parents=True)
        for n in (2, 3):
            actual = sys / f"devices/sd/mmcblk0/mmcblk0p{n}"
            actual.mkdir(parents=True)
            (dev / f"179:{n}").symlink_to(actual)
        emmc = sys / "devices/internal/mmcblk1/mmcblk1p2"
        emmc.mkdir(parents=True)
        (dev / "179:5").symlink_to(emmc)
        compat = hw / "compatible"
        compatible = b"retroidpocket,duolite\x00qcom,sm6125\x00"
        compat.write_bytes(compatible)
        kind = card / "device/type"
        kind.write_text("SD\n")
        mounts = proc / "mountinfo"
        def invoke(n, expect):
            mounts.write_text(f"24 1 179:{n} / / ro - squashfs /dev/block ro\n")
            res = subprocess.run(["sh", str(script)], capture_output=True, text=True)
            if expect is None:
                assert res.returncode and not res.stdout.strip(), res
            else:
                assert not res.returncode and res.stdout.strip() == expect, res
        invoke(2, "a")
        invoke(3, "b")
        invoke(5, None)
        kind.write_text("MMC\n")
        invoke(2, None)
        kind.write_text("SD\n")
        compat.write_bytes(b"retroidpocket,duolite-plus\x00qcom,sm6125\x00")
        invoke(2, None)
        compat.write_bytes(compatible)
        (p / "start").write_text("1\n")
        invoke(2, None)
        (p / "start").write_text("32768\n")
        root2 = block / "mmcblk0p2/uevent"
        root2.write_text("PARTNAME=banana-emmc-a\n")
        invoke(2, None)
        root2.write_text("PARTNAME=banana-root-a\n")
        p4 = block / "mmcblk0p4"
        p4.mkdir()
        (p4 / "uevent").write_text("PARTNAME=unrelated\n")
        invoke(2, None)
        (p4 / "uevent").write_text("PARTNAME=banana-data\n")
        invoke(2, "a")
    print("SD admission: A and B accepted; reject eMMC, Plus, wrong geometry and foreign data")

def test_genimage():
    with tempfile.TemporaryDirectory(prefix="duolite-image-") as temp:
        t = Path(temp)
        paths = {n: t / n for n in ("bin", "images", "build", "target")}
        for p in paths.values():
            p.mkdir()
        cfg = b / "genimage.cfg"
        current = cfg.read_text()
        for value in (
            'partition-table-type = "gpt"', "offset = 16M", "size = 256M", "no-automount = true",
            'extraargs = "-a -F 16 -s 8 -R 8"', "partition banana-root-a", "partition banana-root-b",
            "partition-uuid = \"@DUO_ROOT_A@\"", "partition-uuid = \"@DUO_ROOT_B@\"",
            "size = 1G", "dtbs/qcom/sm6125-retroid-pocket-duo-lite.dtb",
        ):
            assert value in current, value
        assert current.count("size = 1G") == 2 and "partition banana-data" not in current
        assert current.count('image = "rootfs.squashfs"') == 2
        # Exercise the full orchestration including both root reads using
        # a sparse regular-file GPT mock. Native genimage/FAT validation is
        # separate; this synthetic SquashFS header is not a bootable root.
        stub = paths["bin"] / "genimage"
        stub.write_text("""#!/usr/bin/env python3
import sys,struct,re,uuid,zlib
from pathlib import Path
a=sys.argv
cfg=Path(a[a.index('--config')+1]).read_text()
out=Path(a[a.index('--outputpath')+1])
ids=re.findall(r'partition-uuid = "([a-f0-9-]+)"',cfg)
assert len(ids)==2 and ids[0]!=ids[1]
assert ('root=PARTUUID='+ids[0]) in (out/'banana.conf').read_text()
sec=bytearray(512)
struct.pack_into('<HBHBHHBH',sec,11,512,8,8,2,512,0,0xf8,256)
struct.pack_into('<I',sec,32,524288)
sec[510:]=b'\\x55\\xaa'
S=512
total=4751400
types=[uuid.UUID('ebd0a0a2-b9e5-4433-87c0-68b6b72699c7').bytes_le,
       uuid.UUID('0fc63daf-8483-4772-8e79-3d69d8477de4').bytes_le]
keys=[uuid.UUID(int=77)]+[uuid.UUID(x) for x in ids]
parts=[(32768,524288,'boot',0x8000000000000004),
       (557056,2097152,'banana-root-a',0),(2654208,2097152,'banana-root-b',0)]
tab=bytearray(128*128)
for i,(lba,count,label,flags) in enumerate(parts):
 struct.pack_into('<16s16sQQQ72s',tab,i*128,types[bool(i)],keys[i].bytes_le,lba,lba+count-1,
                  flags,label.encode('utf-16le'))
root=bytearray(4096)
struct.pack_into('<4sIIIIHHHHHH',root,0,b'hsqs',1,0,4096,0,5,12,0,1,4,0)
struct.pack_into('<Q',root,40,96)
(out/'rootfs.squashfs').write_bytes(root)
mbr=bytearray(S); mbr[450]=0xee; mbr[510:]=bytes((85,170))
with (out/'banana-duolite.img').open('wb') as f:
 f.truncate(total*S)
 f.write(mbr)
 for pos,other,entry in [(1,total-1,2),(total-1,1,total-33)]:
  h=bytearray(S)
  struct.pack_into('<8sIIIIQQQQ16sQIII',h,0,b'EFI PART',65536,92,0,0,pos,other,34,total-34,
                   uuid.UUID(int=81).bytes_le,entry,128,128,zlib.crc32(tab))
  struct.pack_into('<I',h,16,zlib.crc32(h[:92]))
  f.seek(pos*S); f.write(h)
  f.seek(entry*S); f.write(tab)
 f.seek(16<<20); f.write(sec)
 for lba,*_ in parts[1:]:
  f.seek(lba*S); f.write(root)
""")
        stub.chmod(0o755)
        env = {**os.environ, "PATH": str(paths["bin"]) + ":" + os.defpath,
               "BINARIES_DIR": str(paths["images"]), "BUILD_DIR": str(paths["build"]),
               "TARGET_DIR": str(paths["target"])}
        result = exec_ok("sh", str(b / "post-image.sh"), env=env)
        assert "FAT16 boot profile verified" in result.stdout
        data = paths["images"] / "banana-duolite.img.gz"
        assert data.is_file() and (paths["images"] / "banana-duolite.img.gz.sha256").is_file()
        with gzip.open(data) as fp:
            fp.seek((16 << 20) + 510)
            assert fp.read(2) == b"\x55\xaa"
        real = paths["images"] / "banana-duolite.img"
        with real.open("r+b") as fp:
            fp.seek((16 << 20) + 13)
            fp.write(b"\x04")
        corrupt = subprocess.run(["python3", str(b / "verify-boot-fat.py"), str(real)], capture_output=True)
        assert corrupt.returncode != 0
        with real.open("r+b") as fp:
            fp.seek(2654208*512)
            fp.write(bytes(4))
        missing = subprocess.run(["python3", str(b / "verify-duolite-ab.py"), "verify",
                                  str(real), str(paths["images"] / "rootfs.squashfs")], capture_output=True)
        assert missing.returncode != 0 and b"root B" in missing.stderr
    print("Genimage orchestration: fresh distinct PARTUUIDs, exact FAT16 BPB validator, gzip and checksum; bad profile rejected")

def test_registry():
    spec = importlib.util.spec_from_file_location("qualify_systems", b / "qualify-systems.py")
    q = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(q)
    with tempfile.TemporaryDirectory(prefix="duolite-registry-") as temp:
        t = Path(temp)
        def put(name, data, exe=False):
            p = t / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
            p.chmod(0o755 if exe else 0o644)
        a64 = b"\x7fELF\x02\x01" + bytes(10) + struct.pack("<HH", 3, 183)
        amd64 = b"\x7fELF\x02\x01" + bytes(10) + struct.pack("<HH", 3, 62)
        put("usr/bin/retroarch", a64, True)
        put("usr/lib/libretro/pcsx_rearmed_libretro.so", a64)
        put("usr/lib/libretro/picodrive_libretro.so", a64)
        put("usr/lib/libretro/gpsp_libretro.so", amd64)
        for launcher in ("run-retroarch", "run-ps1", "run-nds", "run-easyemu", "run-port", "run-store-app", "run-store"):
            put("usr/libexec/banana/" + launcher, b"#!/bin/sh\n", True)
        (t / "usr/lib/libretro/fbneo_libretro.so").symlink_to("/etc/passwd")
        parent = b.parents[2]
        platform = parent / "system/rootfs/etc/banana/systems.conf"
        original = platform.read_text()
        filtered, hidden = q.render(original, t)
        assert "[megadrive]" in filtered and "[psx]" not in filtered  # forged header is not a qualified portable DSO
        assert "run = /usr/libexec/banana/run-retroarch picodrive %ROM%" in filtered
        assert "[files]" in filtered
        assert all(k in hidden for k in ("gba","nds","psp","fbneo","ports","storeapps","rocknixdsstore"))
        # An installed core alone must not expose a non-executable launcher.
        ra_launcher = t / "usr/libexec/banana/run-retroarch"
        ra_launcher.chmod(0o644)
        assert "megadrive" in q.render(original, t)[1]
        ra_launcher.chmod(0o755)
        assert "[megadrive]" in q.render(original, t)[0]
        (t / "usr/lib/libretro/fbneo_libretro.so").unlink()
        put("usr/lib/libretro/fbneo_libretro.so", a64)
        put("usr/bin/rocknixds-store-ui", a64, True)
        put("bin/bash", amd64, True)
        assert "storeapps" in q.render(original, t)[1]
        put("bin/bash", a64, False)
        assert "storeapps" in q.render(original, t)[1]
        put("bin/bash", a64, True)
        assert "[storeapps]" in q.render(original, t)[0]
        (t / "bin/bash").unlink()
        put("usr/bin/bash", a64, True)
        put("usr/bin/python3", a64, True)
        put("usr/libexec/banana/port-supervisor.py", b"#!/usr/bin/python3\n", True)
        filtered, hidden = q.render(original, t)
        assert all("[%s]" % k in filtered for k in ("ports", "storeapps", "rocknixdsstore"))
        # A forged ELF header alone cannot establish FBNeo source, owner,
        # private-use ABI receipt or notice qualification.
        assert "fbneo" in hidden and "[fbneo]" not in filtered
        alias = next(x for x in original.splitlines() if x.startswith("aliases = fbneo"))
        assert alias not in filtered
        (t / "usr/bin/retroarch").chmod(0o644)
        filtered, hidden = q.render(original, t)
        assert "fbneo" in hidden and "megadrive" in hidden and "psx" in hidden
        assert all("[%s]" % k in filtered for k in ("ports", "storeapps", "rocknixdsstore", "files"))
        assert platform.read_text() == original
    print("Registry: keep verified .41 routes and aliases; reject missing/wrong-arch/non-executable or escaping binaries")

if __name__ == "__main__":
    test_overlay_executables()
    test_public_owner_clean_ota_feed()
    test_gate()
    test_genimage()
    test_registry()

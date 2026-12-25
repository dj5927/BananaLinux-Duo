#!/usr/bin/env python3
"""Validate the staged SD-only Duo board. No installed data/partitions are accessed."""
import json
import os
import runpy
import stat
import sys
from pathlib import Path

if len(sys.argv) not in (2,3) or (len(sys.argv)==3 and sys.argv[2]!="--owner-clean"):
    raise SystemExit("expected staging root, optionally --owner-clean")
owner_clean=len(sys.argv)==3
root = Path(sys.argv[1])
if not root.is_absolute() or root == Path("/") or root.resolve(strict=True) != root:
    raise SystemExit("expected a canonical Buildroot staging directory")
if (root / "etc/banana/board").read_text().strip() != "duolite":
    raise SystemExit("unexpected hardware profile")
if (root / "etc/banana/update-family").read_text().strip() != "duolite-rgds-v1":
    raise SystemExit("unexpected update family")
if os.path.lexists(root / "etc/banana/update-enabled"):
    raise SystemExit("development image must not enable OTA")
if any(os.path.lexists(root / "etc/banana" / name) for name in ("private-ota-enabled", "private-ota-identity.json", "private-ota-public.pem")):
    raise SystemExit("ordinary development root must not contain private OTA identity or enable marker")
required_exec = (
    "etc/init.d/rcS", "usr/libexec/banana/update", "usr/libexec/banana/update-duolite-boot",
    "usr/libexec/banana/update-duolite-rgds", "usr/libexec/banana/duolite-ota-preflight",
    "usr/libexec/banana/duo-ota-feed-policy",
    "usr/libexec/banana/duolite-private-ota-policy",
    "usr/libexec/banana/duolite-launch-hardware", "usr/libexec/banana/duolite-audio",
    "usr/libexec/banana/volume-duolite",
    "usr/libexec/banana/duolite-sd-profile", "usr/libexec/banana/duolite-service",
    "usr/libexec/banana/duolite-support-summary", "usr/libexec/banana/firstboot",
    "usr/libexec/banana/userdata-backup", "usr/libexec/banana/userdata-backup.py",
    "usr/libexec/banana/data-layout",
    "usr/libexec/banana/run-retroarch", "usr/libexec/banana/run-bananafront",
)
required_paths = (
    "etc/banana/hardware.env", "etc/udev/rules.d/99-duolite-touchscreens.rules",
    "usr/libexec/banana/rom-folder-layout.py", "usr/libexec/banana/raw-console-saves.py",
    "usr/libexec/banana/ps1-lite-storage.py",
    "etc/udev/rules.d/99-duolite-gamepad.rules", "usr/bin/tqftpserv", "usr/bin/rmtfs",
    "usr/share/alsa/ucm2/Qualcomm/sm6125/HiFi-RetroidPocketDuoLite.conf",
)
firmware_paths = (
    "lib/firmware/qcom/a630_sqe.fw", "lib/firmware/qcom/sm6125/modem.mbn",
    "lib/firmware/qcom/sm6125/adsp.mbn", "lib/firmware/qcom/sm6125/wlanmdsp.mbn",
    "lib/firmware/ath10k/WCN3990/hw1.0/retroid-duolite/board-2.bin",
    "lib/firmware/ath10k/WCN3990/hw1.0/retroid-duolite/firmware-5.bin",
    "lib/firmware/qca/cmbtfw13.tlv", "lib/firmware/qca/retroid-duolite/cmnv13.bin",
)
private_feed = "usr/libexec/banana/duolite-ota-feed"
source_root = Path(__file__).resolve().parents[3]
public_manifest = source_root / "tools/duolite/public-source-omissions.json"

def public_feed_is_omitted():
    # A private owner-clean checkout without the public manifest retains
    # its existing required helper. A public owner-clean export must prove
    # both exact overlay paths were excluded and reject the staged helper.
    if not os.path.lexists(public_manifest):
        return False
    if public_manifest.is_symlink() or not public_manifest.is_file():
        raise ValueError("unsafe public source omission manifest")
    meta = json.loads(public_manifest.read_text())
    expected = {"system/rootfs/" + private_feed,
                "buildroot/board/duolite/rootfs/" + private_feed}
    omitted = [e.get("path") for e in meta.get("omitted", [])]
    if meta.get("schema") != "duolite-public-source-omissions-v1" or any(omitted.count(p) != 1 for p in expected):
        raise ValueError("public owner-clean missing exact OTA feed omission record")
    if any(os.path.lexists(source_root / p) for p in expected):
        raise ValueError("private OTA feed present in public source overlay")
    return True

errors = []
owner_marker=root/"etc/banana/owner-root-incomplete"
if owner_clean:
    if owner_marker.is_symlink() or not owner_marker.is_file() or owner_marker.read_text()!="duolite-owner-clean-root-not-bootable-v1\n":
        errors.append("owner-clean incomplete marker missing")
    else:
        try:
            policy=runpy.run_path(str(Path(__file__).with_name("owner-clean-stage.py")))
            policy["audit"](root,policy["load_policy"](),final=False)
        except (OSError,ValueError) as exc:
            errors.append(str(exc))
else:
    if os.path.lexists(owner_marker):errors.append("owner-clean marker present in ordinary private image")
    required_paths+=firmware_paths
try:
    if owner_clean and public_feed_is_omitted():
        if os.path.lexists(root / private_feed):
            errors.append("private OTA feed forbidden in public owner-clean root")
    else:
        required_exec += (private_feed,)
except (OSError, ValueError, TypeError, AttributeError) as exc:
    errors.append(str(exc))
for name in required_exec:
    fp = root / name
    if not fp.is_file() or fp.is_symlink() or not fp.stat().st_mode & stat.S_IXUSR:
        errors.append("missing executable: " + name)
for name in required_paths:
    fp = root / name
    if not fp.is_file() or not fp.stat().st_size:
        errors.append("missing board component: " + name)
for name in (
    "emmc-reinstall", "emmc-install", "emmc-remove", "media-layout", "boot-guard",
    "rgds-imu", "duolite-early-log", "duolite-import-network", "duolite-log-watch",
):
    if os.path.lexists(root / "usr/libexec/banana" / name):
        errors.append("foreign or retired helper present: " + name)
for name, destination in (
    ("var/lib/alsa", "/run/banana/alsa"), ("var/lib/tqftpserv", "/run/banana/tqftpserv"),
    ("var/lib/bluetooth", "/run/banana/bluetooth"), ("var/lib/bluealsa", "/run/banana/bluealsa"),
    ("etc/resolv.conf", "../run/resolv.conf"),
):
    target = root / name
    if not target.is_symlink() or os.readlink(target) != destination:
        errors.append("incorrect writable mount link: " + name)
if errors:
    raise SystemExit("\n".join(errors))
print("Duo Lite board staging and SD-only guard inventory passed")

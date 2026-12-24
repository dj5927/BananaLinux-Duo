#!/usr/bin/env python3
"""Check actual resolved config, not merely requested defconfig."""
import sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
config=Path(sys.argv[1]).read_text().splitlines()
req={
 "BR2_aarch64=y","BR2_cortex_a73=y","BR2_BANANA_DUOLITE=y",
 "BR2_ROOTFS_DEVICE_CREATION_DYNAMIC_EUDEV=y","BR2_PACKAGE_MESA3D_ADRENO=y",
 "BR2_PACKAGE_QCOM_QRTR=y","BR2_PACKAGE_QCOM_RMTFS=y","BR2_PACKAGE_QCOM_TQFTPSERV=y",
 "BR2_PACKAGE_QCOM_ADRENO_FIRMWARE=y","BR2_PACKAGE_ALSA_UCM_CONF=y",
 "BR2_PACKAGE_BANANA_UI=y","BR2_PACKAGE_BANANAD=y","BR2_PACKAGE_BANANAFRONT=y",
 "BR2_PACKAGE_RETROARCH=y","BR2_PACKAGE_BANANA_SFTP_SERVER=y",
}
deny={
 "BR2_cortex_a55=y","BR2_TARGET_UBOOT=y","BR2_PACKAGE_ROCKCHIP_RKBIN=y",
 "BR2_PACKAGE_MESA3D_PANFROST=y","BR2_PACKAGE_LIBUDEV_ZERO=y",
 "BR2_PACKAGE_DRASTIC=y","BR2_PACKAGE_SUPERDRASTIC=y","BR2_PACKAGE_POCKET_NATIVE=y",
 "BR2_PACKAGE_BANANA_NATIVE3DS=y","BR2_PACKAGE_BANANA_NTFS_TOOLS=y",
 "BR2_PACKAGE_BANANA_DSCORE=y","BR2_PACKAGE_BANANADS=y","BR2_PACKAGE_BANANA_NANODS=y",
 "BR2_BANANA_DUOLITE_BANANADS_NATIVE_PILOT=y", "BR2_PACKAGE_BANANA_GBADS=y",
 "BR2_PACKAGE_BANANA_PPSSPP_SA202=y", "BR2_PACKAGE_DUO_EASYRPG_PLAYER=y",
 "BR2_PACKAGE_LIBRETRO_FLYCAST2021=y",
}
config=set(config)
if req-config:raise SystemExit("missing Duo options: "+str(req-config))
if deny&config:raise SystemExit("foreign or unqualified options: "+str(deny&config))
declared={x for x in (root/"buildroot/configs/banana_duolite_defconfig").read_text().splitlines() if x.startswith("BR2_") or x.startswith("# BR2_") and x.endswith(" is not set")}
if declared-config:raise SystemExit("dropped defconfig settings: "+str(declared-config))
print("Duo actual Buildroot target: pin, A73, MSM hardware, eudev and conservative core selection PASS")

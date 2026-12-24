#!/usr/bin/env python3
"""Read-only proof of a completed SM7750 Linux Image/modules build; never boots or packages it."""
import argparse
import hashlib
import json
import mmap
from pathlib import Path, PurePosixPath
import re
import struct

HERE = Path(__file__).resolve().parent
LOCK = json.loads((HERE/"kernel-source.lock.json").read_text())
RELEASE = LOCK["linux"]["version"]
FDT = {
    "qcom/sm7750-retroidpocket-duo.dtb": "b76ea74243429c1ac9acd16b5304b00432896baf4bd5593ebca232587234c7dd",
    "qcom/sm7750-retroidpocket-duo-lite-plus.dtb": "4050c2af602c28f633b4e55581d1b4ae205a5bd9c139c1356cacd3df19668871",
}
BUILTIN = {
    "Eliza DRM/DPU and Adreno": ("DRM_MSM", "drivers/gpu/drm/msm/msm.ko",
                                "qcom,eliza-dpu", "qcom,eliza-mdss", "qcom,adreno", "qcom/gen71700_gmu.bin"),
    "Duo upper AMOLED": ("DRM_PANEL_VISIONOX_VTDR6130_COG",
                         "drivers/gpu/drm/panel/panel-visionox-vtdr6130-cog.ko", "vtdr6130,rpduo"),
    "Duo lower AMOLED": ("DRM_PANEL_ILITEK_IL97680A",
                        "drivers/gpu/drm/panel/panel-ilitek-il97680a.ko", "retroidpocket,rpduo-panel-bottom"),
    "Lite Plus upper TFT": ("DRM_PANEL_RETROID_DUOLITE_PLUS_HX83112A",
                            "drivers/gpu/drm/panel/panel-retroid-duolite-plus-hx83112a.ko", "retroidpocket,duolite-plus-hx83112a"),
    "Lite Plus lower TFT": ("DRM_PANEL_RETROID_DUOLITE_PLUS_GH7005",
                            "drivers/gpu/drm/panel/panel-retroid-duolite-plus-gh7005.ko", "retroidpocket,duolite-plus-gh7005"),
    "Duo top and both bottom FT5452 touch": ("TOUCHSCREEN_EDT_FT5X06",
                                             "drivers/input/touchscreen/edt-ft5x06.ko", "focaltech,ft5452"),
}
MODULAR = {
    "Lite Plus upper Himax touch": ("TOUCHSCREEN_HIMAX_HX83112B",
                                     "drivers/input/touchscreen/himax_hx83112b.ko", "himax,hx83112a"),
    "WCN7750 Wi-Fi": ("ATH12K","drivers/net/wireless/ath/ath12k/wifi7/ath12k_wifi7.ko","qcom,wcn7750-wifi"),
    "ath12k base": ("ATH12K","drivers/net/wireless/ath/ath12k/ath12k.ko"),
    "Eliza machine audio": ("SND_SOC_SC8280XP","sound/soc/qcom/snd-soc-sc8280xp.ko","qcom,eliza-sndcard"),
    "LPASS AudioReach DSP": ("SND_SOC_QDSP6_APM","sound/soc/qcom/qdsp6/snd-q6apm.ko"),
    "Duo family speaker amp": ("SND_SOC_AW88166","sound/soc/codecs/snd-soc-aw88166.ko","awinic,aw88166"),
    "Duo family ES8326 audio codec": ("SND_SOC_ES8326","sound/soc/codecs/snd-soc-es8326.ko","everest,es8326"),
    "Qualcomm PAS remoteproc": ("QCOM_Q6V5_PAS","drivers/remoteproc/qcom_q6v5_pas.ko"),
    "Duo family gamepad": ("JOYSTICK_RSINPUT","drivers/input/joystick/rsinput.ko"),
}

def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def hash_file(path):
    with path.open("rb") as f:
        return {"bytes": path.stat().st_size, "sha256": hashlib.file_digest(f,"sha256").hexdigest()}

def elf_header(path, etype):
    with path.open("rb") as f:
        h = f.read(64)
    check(len(h)==64 and h[:7]==b"\x7fELF\x02\x01\x01",f"not a little-endian ELF64: {path.name}")
    et, machine = struct.unpack_from("<HH",h,16)
    check(et==etype and machine==183,f"unexpected ELF type/machine: {path.name}")

def raw_image_header(path):
    with path.open("rb") as f:
        h = f.read(64)
    check(len(h)==64 and h[56:60]==b"ARM\x64","invalid ARM64 Linux Image header")
    text_offset,image_size,flags = struct.unpack_from("<QQQ",h,8)
    check(image_size>0 and path.stat().st_size>64 and not flags&1,"inconsistent little-endian ARM64 Image flags/size")
    return {"text_offset": text_offset, "declared_memory_size": image_size, "flags": flags}

def image_contains(path, markers):
    with path.open("rb") as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as mm:
        for marker in markers:
            check(mm.find(marker.encode()+b"\x00")!=-1,f"missing compiled match {marker} in {path.name}")

def member_paths(path, allow_kernel_prefix=False):
    members=[]
    for line in path.read_text().splitlines():
        if not line:
            continue
        if allow_kernel_prefix:
            line=line.removeprefix("kernel/")
        p=PurePosixPath(line)
        check(not p.is_absolute() and ".." not in p.parts and p.suffix in (".o",".ko"),
              f"unqualified Kbuild member name: {line}")
        members.append(str(p.with_suffix(".ko")))
    check(len(set(members))==len(members),f"duplicate Kbuild entry in {path.name}")
    return members

def collect(build, src, log, status):
    check(status.read_text().strip()=="0","Image/modules build did not report success")
    body=log.read_text(errors="replace")
    check(bool(re.search(r"^FINISH \S+ status=0$",body,re.M)),"kernel build log is not complete")
    expected=f"linux_sha256={LOCK['linux']['sha256']}\narmada={LOCK['armada']['commit']}\npatches={LOCK['armada']['series_count']}\n"
    check((src/".banana-sm7750-source").read_text()==expected,"wrong source preparation identity")
    check((build/"include/config/kernel.release").read_text().strip()==RELEASE,"incorrect kernel release")
    config=(build/".config").read_text()
    configured=set(config.splitlines())
    requested={line for line in (src/".banana-sm7750-kconfig").read_text().splitlines()
               if re.match(r"^(CONFIG_[A-Z0-9_]+=|# CONFIG_[A-Z0-9_]+ is not set$)",line)}
    check(requested<=configured,"required donor config settings differ")
    check({'CONFIG_ARM64=y','CONFIG_ARCH_QCOM=y','CONFIG_DRM_MSM_DSI=y','CONFIG_ATH12K_AHB=y',
           'CONFIG_DEBUG_INFO_BTF=y','CONFIG_BPF_SYSCALL=y','CONFIG_EXTRA_FIRMWARE=""'} <= configured,
          "missing key board features or unexpected request to embed firmware")
    image=build/"arch/arm64/boot/Image"
    arm_header=raw_image_header(image)
    elf_header(build/"vmlinux",3 if "CONFIG_RELOCATABLE=y" in configured else 2)
    with image.open("rb") as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as mm:
        version=re.search(rb"Linux version "+re.escape(RELEASE.encode())+rb" \([^\n\x00]+",mm)
        check(version is not None,"version banner missing from raw Image")
        contained_version=version.group().decode("ascii")
    artifacts={"arch/arm64/boot/Image":hash_file(image),"vmlinux":hash_file(build/"vmlinux"),
               ".config":hash_file(build/".config"),"modules.order":hash_file(build/"modules.order"),
               "modules.builtin":hash_file(build/"modules.builtin"),"System.map":hash_file(build/"System.map")}
    for name, expected_sha in FDT.items():
        rel="arch/arm64/boot/dts/"+name
        artifacts[rel]=hash_file(build/rel)
        check(artifacts[rel]["sha256"]==expected_sha,f"differs from independently qualified DTB: {name}")
    builtins=set(member_paths(build/"modules.builtin",allow_kernel_prefix=True))
    modules=sorted(member_paths(build/"modules.order"))
    module_info={}
    aggregate=hashlib.sha256()
    needed={values[1] for values in MODULAR.values()}
    check(needed<=set(modules),"required module absent from Kbuild inventory")
    for rel in modules:
        path=build/rel
        elf_header(path,1)
        summary=hash_file(path)
        aggregate.update(f"{rel}\t{summary['bytes']}\t{summary['sha256']}\n".encode())
        if rel in needed:
            module_info[rel]=summary
    drivers={}
    for label,(sym,rel,*markers) in BUILTIN.items():
        check(f"CONFIG_{sym}=y" in configured and rel in builtins,f"not linked in: {label}")
        image_contains(image,markers)
        drivers[label]={"linkage":"built-in","kconfig":sym,"kbuild_member":rel,"compiled_strings":markers}
    for label,(sym,rel,*markers) in MODULAR.items():
        check(f"CONFIG_{sym}=m" in configured,f"module config mismatch: {label}")
        # of:N*T*C<compatible>C* aliases are not standalone strings. Search
        # the actual module .modinfo payload through its bounded ASCII bytes.
        with (build/rel).open("rb") as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as mm:
            check(mm.find(f"vermagic={RELEASE} ".encode())!=-1,f"wrong module vermagic: {label}")
            for marker in markers:
                check(mm.find(marker.encode())!=-1,f"missing compatible in module {rel}: {marker}")
        drivers[label]={"linkage":"module","kconfig":sym,"kbuild_member":rel,
                        "compiled_strings":markers,**module_info[rel]}
    return {"status":"ARM64 Image and modules compiled; not boot or release qualification",
            "source":LOCK["linux"],"armada_commit":LOCK["armada"]["commit"],"patches":LOCK["armada"]["series_count"],
            "verifier":"kernel-image-receipt.py","machine":"AArch64","release":RELEASE,
            "image_header":arm_header,"image_banner":contained_version,"artifacts":artifacts,
            "drivers":drivers,"module_count":len(modules),"module_inventory_sha256":aggregate.hexdigest(),
            "module_inventory_format":"sorted relative .ko path<TAB>bytes<TAB>sha256<LF>",
            "limitations":["Panel probe and input/audio/Wi-Fi module load order need future real boot integration",
                           "firmware, A/B/boot-media paths, device behavior and redistribution not qualified"]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("build",type=Path)
    p.add_argument("source",type=Path)
    p.add_argument("log",type=Path)
    p.add_argument("status",type=Path)
    a=p.parse_args()
    try:
        print(json.dumps(collect(a.build,a.source,a.log,a.status),indent=2,sort_keys=True))
    except (ValueError,OSError) as e:
        p.exit(1,str(e)+"\n")

if __name__=="__main__":
    main()

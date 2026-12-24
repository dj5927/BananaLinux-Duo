#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Stage a shared Qt 6.12.1 QA SDK without changing firmware defaults."""
import argparse
import os
from pathlib import Path
import subprocess


HERE = Path(__file__).resolve().parent
VERSION = "6.12.1"
TARGET = ("QT6BASE", "QT6WAYLAND", "QT6MULTIMEDIA", "QT6SHADERTOOLS",
          "QT6DECLARATIVE", "QT6SVG", "QT6TOOLS")
HOST = ("HOST_QT6BASE", "HOST_QT6WAYLAND", "HOST_QT6TOOLS",
        "HOST_QT6SHADERTOOLS", "HOST_QT6DECLARATIVE", "HOST_QT6SVG")
REQUIRED = ("QT6BASE", "QT6BASE_CONCURRENT", "QT6BASE_DBUS", "QT6BASE_VULKAN",
            "QT6BASE_WAYLAND_QA", "QT6MULTIMEDIA", "QT6MULTIMEDIA_ALSA",
            "QT6SHADERTOOLS", "WAYLAND", "LIBXKBCOMMON", "HOST_QT6TOOLS", "HOST_QT6TOOLS_LINGUIST_TOOLS",
            "WESTON_DEFAULT_HEADLESS", "MESA3D_ADRENO", "VULKAN_LOADER")


def fragment(path):
    return [line for line in path.read_text().splitlines()
            if line and (not line.startswith("#") or line.startswith("# BR2_"))]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observe-closure-only", action="store_true", help="metadata observation only: report, never approve, closure drift")
    parser.add_argument("repo", type=Path)
    parser.add_argument("buildroot", type=Path)
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve(strict=True)
    br = args.buildroot.resolve(strict=True)
    work = args.work.resolve()
    external = repo / "buildroot"
    if work.exists() or work == repo or work == br or repo in work.parents or br in work.parents:
        parser.error("use a fresh QA directory outside both source trees")
    pinned = "679b9ead7620bbf193620d1ebf56f53c1764d37a"
    if subprocess.check_output(["git","-C",str(br),"rev-parse","HEAD"],text=True).strip()!=pinned:
        parser.error("expected exactly Buildroot 2026.02.3 commit "+pinned)
    if subprocess.check_output(["git","-C",str(br),"status","--porcelain"],text=True).strip():
        parser.error("Buildroot input checkout is not clean")
    subprocess.run(["git","-C",str(repo),"diff","--quiet","HEAD","--","buildroot"],check=True)
    if not (external/"external.desc").is_file():
        parser.error("expected current BananaLinux-Duo source external tree")
    work.mkdir()
    local = work / "br"
    subprocess.run(["cp", "-a", "--reflink=auto", str(br), str(local)], check=True)
    for name in ("buildroot-qt6121.patch", "buildroot-qtbase-wayland.patch"):
        patch = HERE / name
        for opts in (["--check"], []):
            subprocess.run(["git", "-C", str(local), "apply", *opts, str(patch)],
                           check=True)
    config = work / "duolite-qt6121.defconfig"
    config.write_text((HERE / "package-only.defconfig").read_text())
    env = {k: v for k, v in os.environ.items() if k not in
           {"MAKEFLAGS", "MFLAGS", "GNUMAKEFLAGS", "KCONFIG_CONFIG"}}
    make = ["make", "-C", str(local), "O=" + str(work / "out"),
            "BR2_EXTERNAL=" + str(external)]
    subprocess.run(make + ["BR2_DEFCONFIG=" + str(config), "defconfig"],
                   check=True, env=env)
    selected = set((work / "out/.config").read_text().splitlines())
    for option in REQUIRED:
        if "BR2_PACKAGE_" + option + "=y" not in selected:
            raise SystemExit("Missing QA config: " + option)
    forbidden = ("WESTON_DRM", "WESTON_XWAYLAND", "QT6WAYLAND",
                 "QT6BASE_XCB", "QT6BASE_EGLFS", "QT6TOOLS",
                 "QT6DECLARATIVE", "QT6SVG")
    for pkg in forbidden:
        if "BR2_PACKAGE_" + pkg + "=y" in selected:
            raise SystemExit("Unexpected package in client-only QA: " + pkg)
    forbidden_image=("BR2_LINUX_KERNEL","BR2_TARGET_ROOTFS_SQUASHFS","BR2_TARGET_ROOTFS_TAR",
        "BR2_PACKAGE_LINUX_FIRMWARE","BR2_PACKAGE_QCOM_ADRENO_FIRMWARE",
        "BR2_PACKAGE_ROCKNIX_EXTRA_FIRMWARE","BR2_PACKAGE_HOST_GENIMAGE",
        "BR2_PACKAGE_BANANA_UI","BR2_PACKAGE_BANANAD","BR2_PACKAGE_RETROARCH",
        "BR2_PACKAGE_BANANAFRONT","BR2_PACKAGE_XSERVER_XORG_SERVER")
    if any(x+"=y" in selected for x in forbidden_image) or any(
            x.startswith("BR2_PACKAGE_LIBRETRO_") and x.endswith("=y") for x in selected):
        raise SystemExit("Unrelated image, firmware, UI or emulator selected in Qt QA")
    if "BR2_DOWNLOAD_FORCE_CHECK_HASHES=y" not in selected:
        raise SystemExit("Qt QA requires strict source hashes")
    closure=set()
    for name in ("qt6base","qt6multimedia","qt6shadertools","host-qt6tools","weston","xkeyboard-config"):
        out=subprocess.check_output(make+["-s",name+"-show-recursive-depends"],text=True,env=env)
        closure.update(out.split())
    if any(x in {"linux","linux-firmware","rocknix-extra-firmware","qcom-adreno-firmware","wireless-regdb",
                 "host-genimage","banana-ui","bananad","retroarch","bananafront"} or
           x.startswith("libretro-") for x in closure):
        raise SystemExit("Unrelated image, firmware, UI or emulator in Qt package dependency closure")
    actual = "\n".join(sorted(closure))+"\n"
    if actual != (HERE/"package-closure.txt").read_text():
        if not args.observe_closure_only:
            raise SystemExit("Qt dependency closure drift: review source and notices before building")
        print("QT_CLOSURE_OBSERVATION_ONLY: host closure drift, not approved for compilation")
    (work/"DEPENDENCIES.txt").write_text(actual)
    for opt in selected:
        if opt.startswith("BR2_PACKAGE_QT6") and opt.endswith("=y"):
            pkg = opt.split("=", 1)[0].removeprefix("BR2_PACKAGE_")
            if pkg not in {"QT6", "QT6_ARCH_SUPPORTS", "QT6_GL_SUPPORTS"} and not any(
                    pkg == m or pkg.startswith(m + "_") for m in TARGET):
                raise SystemExit("Qt module outside this backport: " + pkg)

    keys = [p + "_VERSION" for p in TARGET + HOST]
    keys += ["QT6BASE_SITE", "QT6BASE_CONF_OPTS", "HOST_QT6BASE_CONF_OPTS",
             "QT6BASE_DEPENDENCIES", "HOST_QT6BASE_DEPENDENCIES", "QT6MULTIMEDIA_DEPENDENCIES",
             "HOST_QT6TOOLS_DEPENDENCIES", "HOST_QT6TOOLS_CONF_OPTS", "VULKAN_LOADER_CONF_OPTS",
             "CMAKE_VERSION"]
    report = subprocess.check_output(make + ["-s", "--no-print-directory", "printvars",
                                     "VARS=" + " ".join(keys)], text=True, env=env)
    fields = dict(line.split("=", 1) for line in report.splitlines() if "=" in line)
    for key in ("QT6BASE_VERSION", "HOST_QT6BASE_VERSION", "QT6WAYLAND_VERSION",
                "HOST_QT6WAYLAND_VERSION", "QT6MULTIMEDIA_VERSION", "QT6SHADERTOOLS_VERSION",
                "HOST_QT6SHADERTOOLS_VERSION", "HOST_QT6TOOLS_VERSION"):
        if fields.get(key) != VERSION:
            raise SystemExit(f"Expected {key}={VERSION}, got {fields.get(key)}")
    for key, word in (("QT6BASE_DEPENDENCIES", "wayland"),
                      ("QT6BASE_DEPENDENCIES", "host-wayland"),
                      ("QT6BASE_CONF_OPTS", "-DFEATURE_wayland=ON"),
                      ("QT6BASE_CONF_OPTS", "-DFEATURE_waylandscanner=ON"),
                      ("HOST_QT6BASE_DEPENDENCIES", "host-wayland"),
                      ("HOST_QT6BASE_CONF_OPTS", "-DFEATURE_qtwaylandscanner=ON"),
                      ("QT6MULTIMEDIA_DEPENDENCIES", "qt6shadertools"),
                      ("HOST_QT6TOOLS_DEPENDENCIES", "host-qt6base")):
        if word not in fields.get(key, "").split():
            raise SystemExit(f"Missing {word} in {key}")
    if tuple(map(int, fields["CMAKE_VERSION"].split(".")[:2])) < (3, 25):
        raise SystemExit("Qt 6.12 requires host CMake >= 3.25")
    if "-DBUILD_WSI_WAYLAND_SUPPORT=ON" not in fields["VULKAN_LOADER_CONF_OPTS"].split():
        raise SystemExit("Vulkan loader must select Wayland WSI")
    (work / "RECIPE.txt").write_text(report)
    print("DUOLITE_QT6121_COMMON_METADATA_OK (configuration only)")


if __name__ == "__main__":
    main()

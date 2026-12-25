# SPDX-License-Identifier: MIT
"""Generate/observe a distinct Qt runtime candidate config; no build admission."""
import argparse
import hashlib
import json
from pathlib import Path
import re


VERSION = "6.12.1"
PROFILE = "qt6121-client-runtime-only-candidate-v1"
REQUIRED = tuple("BR2_PACKAGE_" + name for name in (
    "QT6", "QT6BASE", "QT6BASE_GUI", "QT6BASE_WIDGETS", "QT6BASE_NETWORK",
    "QT6BASE_CONCURRENT", "QT6BASE_DBUS", "QT6BASE_OPENGL", "QT6BASE_OPENGL_ES2",
    "QT6BASE_VULKAN", "QT6BASE_FONTCONFIG", "QT6BASE_PNG", "QT6BASE_JPEG",
    "QT6BASE_BANANA_WAYLAND_RUNTIME", "QT6MULTIMEDIA", "QT6MULTIMEDIA_ALSA",
    "QT6SHADERTOOLS", "WAYLAND", "WAYLAND_PROTOCOLS", "LIBXKBCOMMON", "XKEYBOARD_CONFIG"))
FORBIDDEN = tuple("BR2_PACKAGE_" + name for name in (
    "QT5", "QT6BASE_WAYLAND_QA", "QT6BASE_LINUXFB", "QT6BASE_XCB", "QT6BASE_EGLFS",
    "QT6BASE_OPENGL_DESKTOP", "QT6BASE_SQL", "QT6BASE_PRINTSUPPORT", "QT6WAYLAND",
    "QT6DECLARATIVE", "QT6SVG", "QT6TOOLS", "HOST_QT6TOOLS", "QT6MULTIMEDIA_EXAMPLES",
    "QT6MULTIMEDIA_FFMPEG", "QT6MULTIMEDIA_GSTREAMER", "QT6MULTIMEDIA_PULSEAUDIO",
    "QT6MULTIMEDIA_SPATIALAUDIO", "WESTON", "XSERVER_XORG_SERVER",
    "LINUX_FIRMWARE", "ROCKNIX_EXTRA_FIRMWARE", "QCOM_ADRENO_FIRMWARE",
    "WIRELESS_REGDB", "HOST_GENIMAGE"))
QPA = "BR2_PACKAGE_QT6BASE_DEFAULT_QPA"
BOARD = {"lite": ("BR2_BANANA_DUOLITE", "BR2_BANANA_DUOLITE_OWNER_CLEAN_ROOT", "BR2_cortex_a73"),
         "sm7750": ("BR2_BANANA_SM7750_QUALIFICATION", "BR2_BANANA_SM7750_USERSPACE",
                    "BR2_BANANA_SM7750_BETA3_CANDIDATE", "BR2_cortex_a53")}
SYM = re.compile(r"BR2_[A-Za-z0-9_]+")


def need(ok, message):
    if not ok:
        raise ValueError(message)


def parse(text):
    rows = {}
    for line in text.splitlines():
        if line.startswith("# BR2_") and line.endswith(" is not set"):
            key = line[2:-11]
            value = "n"
        elif line.startswith("BR2_") and "=" in line:
            key, value = line.split("=", 1)
        else:
            continue
        need(SYM.fullmatch(key) and key not in rows and bool(value), "invalid or duplicate config symbol " + key)
        rows[key] = value
    return rows


def base_ok(base, model):
    need(model in BOARD, "explicit target required")
    need(all(base.get(k) == "y" for k in ("BR2_aarch64", "BR2_DOWNLOAD_FORCE_CHECK_HASHES", *BOARD[model])),
         "not exact ARM64 owner-clean/private common candidate board")
    other = BOARD["sm7750" if model == "lite" else "lite"]
    need(not any(base.get(k) == "y" for k in other), "mixed board identity")
    need(base.get("BR2_PACKAGE_QT6") == "n", "expected Qt-free baseline .config")
    need(not any(base.get(k) == "y" for k in FORBIDDEN), "unsupported baseline package selection")
    if model == "sm7750":
        need(not any(base.get(k) == "y" for k in ("BR2_LINUX_KERNEL", "BR2_TARGET_ROOTFS_SQUASHFS", "BR2_TARGET_ROOTFS_TAR")),
             "SM input is not the common userspace candidate")


def generate(text, model):
    base = parse(text)
    base_ok(base, model)
    selected = {**dict.fromkeys(REQUIRED, "y"), **dict.fromkeys(FORBIDDEN, "n"), QPA: '"wayland"'}
    # Preserve all original unrelated resolved config choices, including every
    # existing SA route and core. Kconfig must resolve new dependencies later.
    result = []
    for line in text.splitlines():
        p = parse(line)
        if not p or not (p.keys() & selected.keys()):
            result.append(line)
    result += ["", "# " + PROFILE]
    result += [f"# {k} is not set" if v == "n" else f"{k}={v}" for k, v in sorted(selected.items())]
    return "\n".join(result) + "\n"


def verify(original, resolved, model):
    base, actual = parse(original), parse(resolved)
    base_ok(base, model)
    need(all(actual.get(k) == "y" for k in REQUIRED), "resolved config missing required Qt runtime modules")
    need(not any(actual.get(k) == "y" for k in FORBIDDEN), "forbidden QA/GUI backend/firmware package selected")
    need(actual.get(QPA) == '"wayland"', "default QPA is not the client Wayland plugin")
    missing = sorted(k for k, v in base.items() if v == "y" and actual.get(k) != "y")
    need(not missing, "existing candidate selections dropped: " + ", ".join(missing))
    # Do not implicitly bless newly selected dependencies or changes in
    # non-boolean package settings. Return deltas for actual graph review.
    delta = {k: [base.get(k), actual.get(k)] for k in sorted(base.keys() | actual.keys()) if base.get(k) != actual.get(k)}
    return {"scope": PROFILE, "model": model, "expected_qt": VERSION,
            "base_config_sha256": hashlib.sha256(original.encode()).hexdigest(),
            "resolved_config_sha256": hashlib.sha256(resolved.encode()).hexdigest(),
            "config_deltas": delta, "required_symbols_resolved": True,
            "source_graph_reviewed": False, "runtime_admitted": False, "distribution_approved": False}


def read(p):
    need(p.is_file() and not p.is_symlink() and p.resolve() == p.absolute(), "expected ordinary canonical config file")
    return p.read_text()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", required=True, choices=BOARD)
    p.add_argument("--base", type=Path, required=True)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--generate", type=Path)
    mode.add_argument("--verify", type=Path)
    args = p.parse_args()
    try:
        base = read(args.base)
        if args.generate:
            out = args.generate.absolute()
            need(out.parent.resolve(strict=True) == out.parent and not out.exists() and not out.is_symlink(),
                 "output must be a fresh ordinary config in a separate directory")
            with out.open("x", encoding="utf-8") as f:
                f.write(generate(base, args.model))
        else:
            print(json.dumps(verify(base, read(args.verify), args.model), sort_keys=True))
    except (ValueError, OSError) as e:
        p.exit(1, f"Qt runtime metadata candidate refused: {e}\n")


if __name__ == "__main__":
    main()

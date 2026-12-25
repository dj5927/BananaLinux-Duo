#!/usr/bin/env python3
"""Read a raw SquashFS or an image at a supplied byte offset. Never mounts or writes."""
import argparse
import configparser
import json
from pathlib import Path
import subprocess


def routes(data):
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.read_string(data.lstrip("\ufeff"))
    if not cfg.sections():
        raise ValueError("empty system inventory")
    return {name: cfg.get(name, "run", fallback="").strip() for name in cfg.sections()}


def compare(image, offset, baseline):
    if offset < 0 or not image.is_file():
        raise ValueError("expected a regular image and nonnegative byte offset")

    def read(mode, *args):
        return subprocess.check_output(
            ["unsquashfs", "-o", str(offset), mode, str(image.resolve()), *args],
            text=True,
        )

    actual = routes(read("-cat", "etc/banana/systems.conf"))
    files = {line.removeprefix("squashfs-root") for line in read("-ls").splitlines()}
    cores = sorted(Path(f).name.removesuffix("_libretro.so") for f in files
                   if f.startswith("/usr/lib/libretro/") and f.endswith("_libretro.so"))
    missing = {}
    for system, command in actual.items():
        words = command.split()
        if not words:
            missing[system] = "empty route"
        elif words[0].startswith("/") and words[0] not in files:
            missing[system] = words[0]
        elif words[0].endswith("/run-retroarch") and len(words) > 1 and words[1] not in cores:
            missing[system] = words[1]
    return dict(systems=len(actual), cores=cores, missing_paths_or_core_names=missing,
                absent_sections=sorted(baseline.keys() - actual.keys()),
                added_sections=sorted(actual.keys() - baseline.keys()),
                changed_routes={k: actual[k] for k in sorted(actual.keys() & baseline.keys())
                                if baseline[k] != actual[k]})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path, help="RG DS systems.conf")
    parser.add_argument("image", type=Path)
    parser.add_argument("--offset", type=int, default=0)
    a = parser.parse_args()
    print(json.dumps(compare(a.image, a.offset, routes(a.reference.read_text(encoding="utf-8-sig"))),
                     indent=2, ensure_ascii=False))

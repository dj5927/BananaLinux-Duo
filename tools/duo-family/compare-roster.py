"""Offline inventory only. No emulator launch, hardware or feed eligibility claims."""
import configparser
import hashlib
import json
from pathlib import Path
import shlex
import sys

# dj5927/BananaLinux c7fbeb2a728c99e79fb744cd1265351296e4b0c4
# system/rootfs/etc/banana/systems.conf
PIN = "4c7a169482bc4840af32e085f024d9ac9a66093ddb88c8a0486894b8ce44cdd7"


def load(path, pinned=False):
    data = path.read_bytes()
    if pinned and hashlib.sha256(data).hexdigest() != PIN:
        raise ValueError("wrong RGDS reference")
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.read_string(data.decode("utf-8"))
    return {s: cfg[s].get("run", "") for s in cfg.sections()}


def inventory(reference, root):
    systems = load(root / "etc/banana/systems.conf")
    cores = sorted(p.name.removesuffix("_libretro.so")
                   for p in (root / "usr/lib/libretro").glob("*_libretro.so")
                   if not p.is_symlink() and p.is_file() and p.stat().st_size)
    unavailable = []
    for system, command in systems.items():
        args = shlex.split(command)
        if args and args[0].startswith("banana:"):
            continue
        if not args or not args[0].startswith("/") or ".." in args[0].split("/"):
            unavailable.append(system)
            continue
        path = root / args[0][1:]
        if path.is_symlink() or not path.is_file() or not path.stat().st_mode & 0o111:
            unavailable.append(system)
        elif path.name == "run-retroarch" and (len(args) < 2 or args[1] not in cores):
            unavailable.append(system)
    return dict(sections=len(systems), absent=sorted(reference.keys()-systems.keys()),
                added=sorted(systems.keys()-reference.keys()),
                changed=sorted(s for s in reference.keys() & systems.keys()
                               if reference[s] != systems[s]),
                unresolved=sorted(unavailable), cores=cores)


if __name__ == "__main__":
    _, config, lite, shared = sys.argv
    ref = load(Path(config), pinned=True)
    print(json.dumps(dict(reference_sections=len(ref), lite=inventory(ref, Path(lite)),
                          shared=inventory(ref, Path(shared))), indent=2))

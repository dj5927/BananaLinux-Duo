#!/usr/bin/env python3
"""Resolve an isolated, opt-in Duo Lite libretro qualification config (no build)."""
import argparse
import json
from pathlib import Path
import re
import shlex
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
EXTERNAL = ROOT / "buildroot"
BASE = EXTERNAL / "configs/banana_duolite_defconfig"
MANIFEST = EXTERNAL / "board/duolite/portable-core-contract.json"
PIN = "679b9ead7620bbf193620d1ebf56f53c1764d37a"
QUALIFIED = {"libretro-beetle-pce-fast", "libretro-beetle-wswan",
             "libretro-beetle-ngp", "libretro-pcsx-rearmed"}
# Read only built-in Kconfig format; do not accept arbitrary merge fragments.
SET = re.compile(r"(BR2_[A-Z0-9_a-z]+)=(.*)")
UNSET = re.compile(r"# (BR2_[A-Z0-9_a-z]+) is not set")

def options(lines):
    result = {}
    for line in lines:
        if m := SET.fullmatch(line):
            result[m[1]] = m[2]
        elif m := UNSET.fullmatch(line):
            result[m[1]] = "n"
    return result

def selected():
    cores = json.loads(MANIFEST.read_text())["core_sources"]
    packages = {x["package"] for x in cores.values()}
    if packages != QUALIFIED or len(cores) != len(QUALIFIED):
        raise ValueError("only the four audited optional packages are allowed")
    return {"BR2_PACKAGE_" + package.upper().replace("-", "_"): package
            for package in sorted(packages)}

def render(base, cores):
    expected = {f"# {symbol} is not set": f"{symbol}=y" for symbol in cores}
    seen = set()
    result = []
    for line in base.splitlines():
        if line in expected or line in expected.values():
            canonical = line if line in expected else next(k for k,v in expected.items() if v == line)
            if canonical in seen:
                raise ValueError(f"duplicate base config: {line}")
            seen.add(canonical)
            result.append(expected[canonical])
        else:
            result.append(line)
    if seen != set(expected):
        raise ValueError("selected portable cores must be explicitly declared in the Lite defconfig")
    return "\n".join(result) + "\n"

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("buildroot", type=Path, help="Existing source tree at pinned Buildroot 2026.02.3")
    p.add_argument("scratch", type=Path, help="Existing scratch dir; new private output dirs only")
    args = p.parse_args()
    br = args.buildroot.resolve(strict=True)
    scratch = args.scratch.resolve(strict=True)
    br_mk = (br / "Makefile").read_text()
    if (not re.search(r"(?m)^export BR2_VERSION := 2026\.02\.3$", br_mk)
            or subprocess.check_output(["git", "-C", str(br), "rev-parse", "HEAD"], text=True).strip() != PIN):
        p.error("expected pinned Buildroot 2026.02.3")
    cores = selected()
    work = Path(tempfile.mkdtemp(prefix="duolite-core-parity-", dir=scratch))
    base_out, candidate_out = map(lambda n: work / n, ("alpha6-baseline", "portable"))
    def config(out, name, *extra):
        subprocess.run(["make", "-s", "-C", str(br), f"O={out}", f"BR2_EXTERNAL={EXTERNAL}", *extra, name],
                       check=True)
        return out / ".config"
    expected = render(BASE.read_text(), cores)
    defconfig = work / "portable.defconfig"
    defconfig.write_text(expected)
    original = config(base_out, "banana_duolite_defconfig")
    subprocess.run(["python3", str(ROOT / "tools/duolite/check-config.py"), str(original)], check=True)
    candidate = config(candidate_out, "defconfig", f"BR2_DEFCONFIG={defconfig}")
    before = options(original.read_text().splitlines())
    after = options(candidate.read_text().splitlines())
    changed = {k: (before.get(k), after.get(k)) for k in before.keys() | after.keys()
               if before.get(k) != after.get(k) and k not in {"BR2_DEFCONFIG"}}
    wanted = {k: ("n", "y") for k in cores if before.get(k) == "n"}
    if any(after.get(k) != "y" for k in cores) or changed != wanted:
        raise SystemExit(f"Unexpected resolved Kconfig deltas: {changed}")
    print(f"Duo Lite resolved Kconfig: only intended package symbols enabled (new changes {len(wanted)})")
    print("NOT BUILT; optional package-only qualification command:")
    print(shlex.join(["make", "-C", str(candidate_out), *cores.values()]))
    print(f"CONFIG={candidate}")

if __name__ == "__main__":
    main()

"""Compare a full replay with the untouched DC105 headless dashboard."""
from pathlib import Path
from itertools import product
import sys

base, reference = map(Path, sys.argv[1:])
for fn, device, lang in product(("mode", "f1"), ("button", "hat", "stick"), ("ko", "en")):
    run = base / f"{fn}-{device}-{lang}"
    ref = reference.with_name(reference.name + "-" + lang)
    screens = {p.name for p in ref.glob("*.png")}
    if len(screens) != 35 or screens != {p.name for p in run.glob("*.png")}:
        raise ValueError(f"incomplete dashboard {run}")
    for name in sorted(screens) + ["data/rpg-per-game.conf"]:
        if (run/name).read_bytes() != (ref/name).read_bytes():
            raise ValueError(f"unexpected output {run/name}")
    print("PASS", run.name, len(screens), "screens and settings")
